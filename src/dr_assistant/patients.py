"""Patient part of the API. Every step can be saved only when the route allows it."""
import base64
import io
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, File, Request, Response, UploadFile
from PIL import Image
from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from . import reading, storage
from .risk import MIN_AGE, to_features
from .route import route
from .validation import MAX_BYTES, ApiError, decode_upload

router = APIRouter(prefix="/api/v1/patients")
Eye = Literal["OD", "OS"]


class Form(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class NewPatient(Form):
    code: str = Field(pattern=r"^[A-Za-z0-9-]{1,20}$")  # no spaces, so a full name does not fit
    sex: Literal["female", "male"]
    birth_year: int
    diabetes_known: bool

    @model_validator(mode="after")
    def check_year(self):
        if not 0 <= date.today().year - self.birth_year <= 120:
            raise ValueError("The year of birth is not possible")
        return self


class Measurements(Form):
    systolic: int = Field(ge=60, le=260)
    diastolic: int = Field(ge=30, le=160)
    height_cm: float = Field(ge=100, le=230)
    weight_kg: float = Field(ge=25, le=300)
    waist_cm: float = Field(ge=40, le=200)
    bp_medicine: bool
    smoker: bool

    @model_validator(mode="after")
    def check_pressure(self):
        if self.systolic <= self.diastolic:
            raise ValueError("The upper pressure must be higher than the lower one")
        return self


def not_future(day: date) -> date:
    if day > date.today():
        raise ValueError("The date is in the future")
    return day


PastDate = Annotated[date, AfterValidator(not_future)]


class BloodTest(Form):
    hba1c: float = Field(ge=3, le=20)
    taken_on: PastDate


class LabValue(Form):
    name: Literal[tuple(reading.TESTS)]
    value: float
    low: float | None = None  # the normal range printed on the sheet
    high: float | None = None

    @model_validator(mode="after")
    def check_value(self):
        lowest, highest = reading.TESTS[self.name][2:]
        if not lowest <= self.value <= highest:
            raise ValueError("The value is not possible")
        return self


class LabSheet(Form):
    taken_on: PastDate
    values: list[LabValue] = Field(min_length=1, max_length=len(reading.TESTS))


class Decision(Form):
    diabetes: bool
    grade_od: int | None = Field(default=None, ge=0, le=4)
    grade_os: int | None = Field(default=None, ge=0, le=4)
    next_step: str = Field(min_length=1, max_length=300, pattern=r"\S")


def get_patient(db, code: str):
    patient = storage.find_patient(db, code)
    if patient is None:
        raise ApiError(404, "patient_not_found", "There is no patient with this code.")
    return patient


def current_visit(db, code: str) -> tuple:
    patient = get_patient(db, code)
    visit = storage.read_visit(db, storage.find_visits(db, patient["id"])[0])
    return patient, visit, route(visit)


def need_step(path: dict, step: str) -> None:
    if path["current"] != step:
        raise ApiError(409, "wrong_step", "This step is not open now. " + path["reason"])


def need_doctor(request: Request) -> None:
    if request.state.role not in ("doctor", "computer"):
        raise ApiError(403, "doctor_only", "Only the device of the doctor or the main computer can do this.")


def age_of(patient, visit) -> int:
    """Age in the year of the visit. The card has no exact date of birth, so the error is up to one year."""
    return int(visit["created_at"][:4]) - patient["birth_year"]


def lab_rows(lab: dict) -> list[dict]:
    return [{"name": k, "label": t[0], "unit": t[1], **lab[k]} for k, t in reading.TESTS.items() if k in lab]


def card(db, code: str, visit_id: int | None = None) -> dict:
    patient = get_patient(db, code)
    rows = storage.find_visits(db, patient["id"])
    row = rows[0] if visit_id is None else next((r for r in rows if r["id"] == visit_id), None)
    if row is None:
        raise ApiError(404, "visit_not_found", "This patient has no such visit.")
    visit = storage.read_visit(db, row)
    m = visit["measurements"]
    return {"code": patient["code"], "sex": patient["sex"], "birth_year": patient["birth_year"],
            "age": age_of(patient, visit), "diabetes_known": bool(patient["diabetes_known"]),
            "visit": {**visit, "lab": lab_rows(visit["lab"] or {}), "route": route(visit), "is_latest": row["id"] == rows[0]["id"],
                      "pressure_alert": bool(m) and (m["systolic"] >= 180 or m["diastolic"] >= 120)},
            "visits": [{"id": r["id"], "created_at": r["created_at"]} for r in rows]}


@router.get("")
def list_patients(request: Request):
    out = []
    with request.app.state.storage.open() as db:
        for patient in db.execute("SELECT * FROM patients ORDER BY id DESC").fetchall():
            visit = storage.read_visit(db, storage.find_visits(db, patient["id"])[0])
            out.append({"code": patient["code"], "sex": patient["sex"], "age": age_of(patient, visit),
                        "visit_at": visit["created_at"], "route": route(visit)})
    return {"patients": out}


@router.post("", status_code=201)
def create_patient(request: Request, body: NewPatient):
    with request.app.state.storage.open() as db:
        if storage.find_patient(db, body.code):
            raise ApiError(409, "code_exists", "A patient with this code already exists.")
        storage.add_patient(db, body.code, body.sex, body.birth_year, body.diabetes_known)
        return card(db, body.code)


@router.get("/{code}")
def read_patient(request: Request, code: str, visit: int | None = None):
    with request.app.state.storage.open() as db:
        return card(db, code, visit)


@router.delete("/{code}", status_code=204)
def delete_patient(request: Request, code: str):
    need_doctor(request)
    with request.app.state.storage.open() as db:
        db.execute("DELETE FROM patients WHERE id = ?", (get_patient(db, code)["id"],))


@router.post("/{code}/visits", status_code=201)
def new_visit(request: Request, code: str):
    with request.app.state.storage.open() as db:
        patient, _, path = current_visit(db, code)
        if path["current"]:
            raise ApiError(409, "visit_open", "Finish the open visit first.")
        storage.add_visit(db, patient)
        return card(db, code)


@router.put("/{code}/measurements")
def save_measurements(request: Request, code: str, body: Measurements):
    with request.app.state.storage.open() as db:
        patient, visit, _ = current_visit(db, code)
        if visit["blood_tests"] or visit["eyes"] or visit["decision"]:
            raise ApiError(409, "wrong_step", "Later steps are already saved, the measurements cannot be changed.")
        values, risk = body.model_dump(), None
        if not visit["diabetes_known"] and age_of(patient, visit) >= MIN_AGE:
            if request.app.state.risk is None:
                raise ApiError(503, "risk_unavailable", "The risk model is not loaded. Nothing is saved.")
            risk = request.app.state.risk.predict(to_features(age_of(patient, visit), patient["sex"], values))
        storage.save_json(db, visit["id"], "measurements", values)
        storage.save_json(db, visit["id"], "risk", risk)
        return card(db, code)


def add_hba1c(db, visit: dict, value: float, taken_on: date) -> None:
    if visit["blood_dates"] and visit["blood_dates"][0] == taken_on.isoformat():
        raise ApiError(409, "same_day", "The first test has the same date. The second test must be from another day.")
    db.execute("INSERT INTO blood_tests (visit_id, hba1c, taken_on, created_at) VALUES (?, ?, ?, ?)",
               (visit["id"], round(value, 1), taken_on.isoformat(), storage.now()))


@router.post("/{code}/blood-tests", status_code=201)
def save_blood_test(request: Request, code: str, body: BloodTest):
    with request.app.state.storage.open() as db:
        _, visit, path = current_visit(db, code)
        need_step(path, "blood")
        add_hba1c(db, visit, body.hba1c, body.taken_on)
        return card(db, code)


@router.post("/{code}/read-photo")
def read_photo(request: Request, code: str, image: UploadFile = File(...)):
    """Find numbers in a photo of a lab sheet. Nothing is saved, the person checks the answer first."""
    data = image.file.read(MAX_BYTES + 1)
    with request.app.state.storage.open() as db:
        patient, visit, _ = current_visit(db, code)
    if data.startswith(b"%PDF-") and len(data) <= MAX_BYTES:
        picture = None
    else:
        picture = decode_upload(data, upright=True)
        buffer = io.BytesIO()
        picture.save(buffer, "JPEG", quality=95)  # a clean copy, so only a checked image goes to the reader
        data = buffer.getvalue()
    try:
        found = reading.read_photo(data)
    except reading.ReaderUnavailable:
        raise ApiError(503, "reader_unavailable", "Reading of photos does not work on this computer. Type the numbers.") from None
    if found is None:
        is_retina = request.app.state.retina_check
        return {"kind": "eye" if picture and is_retina and is_retina(picture) else "unknown"}
    if found["kind"] == "lab":
        for v in found["values"]:
            v["label"], v["unit"], v["min"], v["max"] = reading.TESTS[v["name"]]
        found["warnings"] = sheet_warnings(found, patient, age_of(patient, visit))
        for private in ("sex", "age", "birth_year"):
            del found[private]
    return found


def sheet_warnings(sheet: dict, patient, age: int) -> list[str]:
    out = []
    if sheet["sex"] and sheet["sex"] != patient["sex"]:
        out.append("The sex on the sheet is not the same as in the card. Check that it is the right patient.")
    if (sheet["age"] is not None and abs(sheet["age"] - age) > 1) or (sheet["birth_year"] and sheet["birth_year"] != patient["birth_year"]):
        out.append("The age on the sheet is not the same as in the card. Check that it is the right patient.")
    if sheet["taken_on"] and (date.today() - date.fromisoformat(sheet["taken_on"])).days > 90:
        out.append("The blood was taken more than three months ago.")
    return out


@router.post("/{code}/lab-sheet", status_code=201)
def save_lab_sheet(request: Request, code: str, body: LabSheet):
    """Save the checked numbers. Only HbA1c moves the patient along the route, the rest is for the doctor to see."""
    with request.app.state.storage.open() as db:
        _, visit, path = current_visit(db, code)
        if path["current"] in (None, "measurements"):
            raise ApiError(409, "wrong_step", "Blood results cannot be added now. " + path["reason"])
        lab = visit["lab"] or {}
        for v in body.values:
            if v.name == "hba1c" and path["current"] == "blood":
                add_hba1c(db, visit, v.value, body.taken_on)
            elif v.name == "hba1c" and not visit["diabetes_known"]:
                raise ApiError(409, "hba1c_saved", "HbA1c is already saved at this visit. Clear this field and save the rest.")
            else:
                lab[v.name] = {"value": v.value, "low": v.low, "high": v.high, "taken_on": body.taken_on.isoformat()}
        storage.save_json(db, visit["id"], "lab", lab)
        return card(db, code)


def need_retina(request: Request, picture: Image.Image) -> None:
    is_retina = request.app.state.retina_check
    if is_retina and not is_retina(picture):
        raise ApiError(422, "not_retina", "This does not look like a photo of the retina. A photo from an eye camera is needed.")


def small_jpeg(picture: Image.Image) -> bytes:
    """A smaller copy for the screen. The new file has no EXIF data from the camera."""
    copy, buffer = picture.copy(), io.BytesIO()
    copy.thumbnail((1200, 1200))
    copy.save(buffer, "JPEG", quality=90)
    return buffer.getvalue()


@router.put("/{code}/eyes/{eye}")
def save_eye(request: Request, code: str, eye: Eye, image: UploadFile = File(...)):
    picture = decode_upload(image.file.read(MAX_BYTES + 1))
    if request.app.state.grader is None:
        raise ApiError(503, "model_unavailable", "The model is not loaded.")
    need_retina(request, picture)

    def open_visit(db):
        _, visit, path = current_visit(db, code)
        # A bad photo can be replaced until the doctor makes a decision.
        if path["current"] != "doctor" or not visit["eyes"]:
            need_step(path, "eyes")
        return visit["id"]

    with request.app.state.storage.open() as db:  # check first, so the slow model does not run for nothing
        open_visit(db)
    result = request.app.state.grader.predict(picture)
    heatmap = result.pop("heatmap")
    with request.app.state.storage.open() as db:
        storage.save_eye(db, open_visit(db), eye, result, small_jpeg(picture), base64.b64decode(heatmap) if heatmap else None)
        return card(db, code)


@router.get("/{code}/visits/{visit_id}/eyes/{eye}/{kind}")
def eye_picture(request: Request, code: str, visit_id: int, eye: Eye, kind: Literal["image", "heatmap"]):
    with request.app.state.storage.open() as db:
        row = db.execute("SELECT image, heatmap FROM eyes JOIN visits ON visits.id = eyes.visit_id "
                         "WHERE visits.id = ? AND visits.patient_id = ? AND eye = ?",
                         (visit_id, get_patient(db, code)["id"], eye)).fetchone()
    if row is None or row[kind] is None:
        raise ApiError(404, "picture_not_found", "There is no such picture.")
    return Response(row[kind], media_type="image/jpeg" if kind == "image" else "image/png")


@router.post("/{code}/decision", status_code=201)
def save_decision(request: Request, code: str, body: Decision):
    need_doctor(request)
    with request.app.state.storage.open() as db:
        patient, visit, path = current_visit(db, code)
        need_step(path, "doctor")
        grades = [body.grade_od, body.grade_os]
        if visit["eyes"] and None in grades:
            raise ApiError(422, "grade_needed", "Confirm or change the grade of both eyes.")
        if not visit["eyes"] and grades != [None, None]:
            raise ApiError(422, "no_photos", "There are no photos in this visit, so there is no grade.")
        if visit["diabetes_known"] and not body.diabetes:
            raise ApiError(422, "diagnosis_known", "Diabetes was diagnosed before this visit. It cannot be removed here.")
        storage.save_json(db, visit["id"], "decision", {**body.model_dump(), "next_step": body.next_step.strip(),
                                                        "created_at": storage.now()})
        if body.diabetes:  # the next visit goes straight to the eyes
            db.execute("UPDATE patients SET diabetes_known = 1 WHERE id = ?", (patient["id"],))
        return card(db, code)
