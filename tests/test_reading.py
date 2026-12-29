"""Tests of reading photos, the lab sheet, phones and the retina check. IDs T17-T20 are from docs/verification-plan.md."""
import base64
import io
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from conftest import local
from dr_assistant import access, reading
from dr_assistant.api import create_app
from test_api import fundus
from test_patients import HEAVY, URL, add, app, blood, client, decide, measure, photo, risk_file, step  # noqa: F401

DEVICES = "/api/v1/devices"
TITLES = ("Исследование", "Результат", "Ед. изм.", "Референс")


def boxes(rows, titles=TITLES, head=()):
    """Text boxes as the reader returns them: a table with four columns."""
    out = [{"text": t, "x": 0.06, "y": 0.02 + i * 0.03, "w": 0.6, "h": 0.02} for i, t in enumerate(head)]
    for i, row in enumerate(([titles] if titles else []) + list(rows)):
        out += [{"text": t, "x": x, "y": 0.2 + i * 0.04, "w": 0.1, "h": 0.02} for t, x in zip(row, (0.06, 0.5, 0.64, 0.8)) if t]
    return out


def view(rows, again=None, **extra):
    lines = boxes(rows, **extra)
    return {"name": "page", "first": lines, "checks": [boxes(again or rows, **extra), lines]}


def values(rows, **extra):
    sheet = reading.read_lab(view(rows, **extra))
    return {v["name"]: v["value"] for v in sheet["values"]} if sheet else None


# T17: numbers from a sheet
def test_t17_sheet_with_mixed_letters():
    rows = [("Гликированный гемоглобин (HВА1с)", "7,1", "%", "4,0 - 6,0"), ("Глюкоза (натощак)", "7,8 ↑", "ммоль/л", "4,1 - 5,9"),
            ("Холестерин ЛПНП", "4,05", "ммоль/л", "< 3,0"), ("Холестерин общий", "6,2", "ммоль/л", "< 5,2"),
            ("CKФ (CKD-EPI)", "74", "мл/мин/1,73м2", "> 90"), ("Гемоглобин", "141", "г/л", "130 - 160")]
    assert values(rows) == {"hba1c": 7.1, "glucose": 7.8, "ldl": 4.05, "cholesterol": 6.2, "egfr": 74, "haemoglobin": 141}
    found = {v["name"]: (v["low"], v["high"]) for v in reading.read_lab(view(rows))["values"]}
    assert found["hba1c"] == (4, 6) and found["ldl"] == (None, 3) and found["egfr"] == (90, None)


@pytest.mark.parametrize("name", ["Глюкоза (моча)", "Средний объем эритроцита", "Средняя глюкоза", "Гемоглобин в эритроците", "Лейкоциты"])
def test_t17_other_tests_are_not_taken(name):
    assert values([(name, "5,1", "ммоль/л", "")]) is None


@pytest.mark.parametrize("row", [
    ("HbA1c", "71", "%", "4,0 - 6,0"),  # the comma is lost
    ("HbA1c", "54", "ммоль/моль", "20 - 42"),  # another unit
    ("HbA1c", "", "%", "4,0 - 6,0"),  # not read: the range must not become the result
    ("HbA1c", "< 4,0", "%", ""), ("HbA1c", "8,бО", "%", ""), ("HbA1c", "8,6O", "%", ""), ("Креатинин", "1.1", "mg/dL", ""), ("СКФ", "", "мл/мин/1,73м2", "> 90")])
@pytest.mark.parametrize("titles", [TITLES, None])
def test_t17_unsure_field_is_empty(row, titles):
    assert list(values([row], titles=titles).values()) == [None]


def test_t17_readings_must_agree():
    assert values([("HbA1c", "6,8", "%", "")], again=[("HbA1c", "6,5", "%", "")]) == {"hba1c": None}
    assert values([("HbA1c", "6,8", "%", ""), ("HbA1c", "7,8", "%", "")]) == {"hba1c": None}


def test_t17_head_of_the_sheet():
    head = ("Пациент: ТЕСТОВ ТЕСТ", "Дата рождения: 02.03.1964", "Дата взятия: 24.12.2026 Пол: Ж Возраст: 62")
    sheet = reading.read_lab(view([("HbA1c", "7,1", "%", "")], head=head))
    assert (sheet["taken_on"], sheet["sex"], sheet["age"], sheet["birth_year"]) == ("2026-12-24", "female", 62, 1964)
    assert "ТЕСТОВ" not in str(sheet)


def picture(blur=False):
    image = Image.new("RGB", (1000, 1000), "white")
    draw = ImageDraw.Draw(image)
    for y in range(20, 1000, 40):
        for x in range(40, 900, 12):
            draw.rectangle((x, y, x + 5, y + 18), fill="black")
    if blur:
        image = image.resize((60, 60)).resize((1000, 1000))
    buffer = io.BytesIO()
    image.save(buffer, "JPEG")
    return buffer.getvalue()


def reader(monkeypatch, *rows, blur=False, **extra):
    import json
    answer = {"views": [{**view(rows, **extra), "image": base64.b64encode(picture(blur)).decode()}]}
    monkeypatch.setattr(reading, "run_reader", lambda mode, data: json.dumps(answer).encode())


def read(client, data=None):
    return client.post(f"{URL}/P-1/read-photo", files={"image": ("sheet.jpg", data or picture())})


def test_t17_read_saves_nothing_and_warns(client, monkeypatch):
    add(client), measure(client)
    before = client.get(f"{URL}/P-1").json()
    reader(monkeypatch, ("HbA1c", "7,1", "%", "4,0 - 6,0"), head=("Пациент: ТЕСТОВ", "Дата взятия: 24.12.2025 Пол: М Возраст: 30"))
    found = read(client).json()
    assert found["kind"] == "lab" and found["values"][0]["value"] == 7.1 and len(found["warnings"]) == 3
    assert "sex" not in found and client.get(f"{URL}/P-1").json() == before
    size = Image.open(io.BytesIO(base64.b64decode(found["image"]))).size
    assert size[1] < 300  # only the row with the result, not the head with the name


def test_t17_blurred_photo_gives_no_numbers(client, monkeypatch):
    add(client)
    reader(monkeypatch, ("HbA1c", "7,1", "%", ""), blur=True)
    assert read(client).json() == {"kind": "blurred"}


def test_t17_reader_is_missing(client):
    add(client)
    assert read(client).status_code == 503 and read(client, b"text").status_code == 415


# T18: saving the checked sheet
def sheet(client, taken=0, **numbers):
    body = {"taken_on": (date.today() - timedelta(days=taken)).isoformat(), "values": [{"name": k, "value": v, "low": None, "high": 5.2} for k, v in numbers.items()]}
    return client.post(f"{URL}/P-1/lab-sheet", json=body)


def test_t18_hba1c_moves_the_route_and_the_rest_is_shown(client):
    add(client)
    assert sheet(client, hba1c=7).status_code == 409  # measurements are first
    measure(client)
    assert step(sheet(client, 5, hba1c=7.1, cholesterol=6.2)) == "blood"
    visit = client.get(f"{URL}/P-1").json()["visit"]
    assert visit["blood_tests"] == [7.1] and [(x["name"], x["value"], x["high"]) for x in visit["lab"]] == [("cholesterol", 6.2, 5.2)]


def test_t18_the_same_sheet_is_not_a_second_test(client):
    add(client), measure(client)
    sheet(client, 5, hba1c=7.1)
    assert sheet(client, 5, hba1c=7.1, glucose=8).json()["error"]["code"] == "same_day"
    visit = client.get(f"{URL}/P-1").json()["visit"]
    assert visit["blood_tests"] == [7.1] and visit["lab"] == []  # all or nothing
    assert blood(client, 7.1, days_ago=5).status_code == 409
    assert step(sheet(client, 1, hba1c=6.9)) == "eyes"
    assert sheet(client, 0, hba1c=6.9).status_code == 409 and sheet(client, 0, glucose=7).status_code == 201


def test_t18_known_diabetes_shows_hba1c(client):
    add(client, known=True), measure(client)
    assert step(sheet(client, hba1c=8.4)) == "eyes"
    assert client.get(f"{URL}/P-1").json()["visit"]["lab"][0]["value"] == 8.4


def test_t18_wrong_values(client):
    add(client), measure(client)
    assert sheet(client, hba1c=71).status_code == 422 and sheet(client, -1, hba1c=7).status_code == 422 and sheet(client).status_code == 422
    assert client.post(f"{URL}/P-1/lab-sheet", json={"taken_on": "2026-12-01", "values": [{"name": "x", "value": 1}]}).status_code == 422


def test_t18_old_database_is_updated(client, app):
    import sqlite3
    db = sqlite3.connect(app.state.storage.path)
    db.executescript("""CREATE TABLE patients (id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE COLLATE NOCASE, sex TEXT, birth_year INTEGER, diabetes_known INTEGER, created_at TEXT);
        CREATE TABLE visits (id INTEGER PRIMARY KEY, patient_id INTEGER, diabetes_known INTEGER, created_at TEXT, measurements TEXT, risk TEXT, decision TEXT);
        CREATE TABLE blood_tests (id INTEGER PRIMARY KEY, visit_id INTEGER, hba1c REAL, created_at TEXT);
        INSERT INTO patients VALUES (1, 'P-1', 'male', 1970, 0, '2026-12-28T10:00:00'); INSERT INTO visits VALUES (1, 1, 0, '2026-12-28T10:00:00', NULL, NULL, NULL);
        INSERT INTO blood_tests VALUES (1, 1, 7.0, '2026-12-28T10:00:00');""")
    db.close()
    visit = client.get(f"{URL}/P-1").json()["visit"]
    assert visit["blood_tests"] == [7.0] and visit["blood_dates"] == [None] and visit["lab"] == []


# T19: phones
ADDRESS = "192.168.7.5"


@pytest.fixture
def network(bundle, risk_file, tmp_path, monkeypatch):
    monkeypatch.setattr(access, "lan_address", lambda: ADDRESS)
    service = create_app(bundle, tmp_path / "p.db", risk_file, lan=True)
    return local(service), lambda: TestClient(service, base_url=f"http://{ADDRESS}:8000", client=("192.168.7.20", 1))


def connect(computer, phone, role):
    token = computer.post(DEVICES + "/invite", json={"role": role}).json()["link"].split("#")[1]
    return token, phone.post(DEVICES + "/join", json={"token": token})


def test_t19_phone_sees_nothing_without_a_code(network):
    computer, new_phone = network
    phone = new_phone()
    add(computer)
    assert phone.get(URL).status_code == 401 and phone.get(f"{URL}/P-1").status_code == 401 and phone.get("/docs").status_code == 401
    assert phone.get("/health").status_code == 401 and phone.get("/static/app.js").status_code == 401
    assert phone.get("/").url.path == "/join" and phone.post(DEVICES + "/invite", json={"role": "doctor"}).status_code == 401
    assert phone.post(DEVICES + "/join", json={"token": "guess"}).status_code == 403


def test_t19_code_works_once_and_can_be_cancelled(network):
    computer, new_phone = network
    phone, other = new_phone(), new_phone()
    token, answer = connect(computer, phone, "nurse")
    assert answer.status_code == 200 and "httponly" in answer.headers["set-cookie"].lower() and "samesite=strict" in answer.headers["set-cookie"].lower()
    assert phone.get(URL).status_code == 200 and phone.get(DEVICES).json() == {"role": "nurse", "lan": True, "devices": []}
    assert other.post(DEVICES + "/join", json={"token": token}).status_code == 403
    device = computer.get(DEVICES).json()["devices"][0]["id"]
    assert phone.delete(f"{DEVICES}/{device}").status_code == 403
    assert computer.delete(f"{DEVICES}/{device}").status_code == 204 and phone.get(URL).status_code == 401


def test_t19_code_gets_old(network, monkeypatch):
    computer, new_phone = network
    token = computer.post(DEVICES + "/invite", json={"role": "nurse"}).json()["link"].split("#")[1]
    later = access.time.time() + access.INVITE_SECONDS + 1
    monkeypatch.setattr(access.time, "time", lambda: later)
    assert new_phone().post(DEVICES + "/join", json={"token": token}).status_code == 403


def test_t19_only_the_doctor_decides(network):
    computer, new_phone = network
    nurse, doctor = new_phone(), new_phone()
    connect(computer, nurse, "nurse"), connect(computer, doctor, "doctor")
    add(nurse), measure(nurse), blood(nurse, 6.0)
    assert decide(nurse).status_code == 403 and nurse.delete(f"{URL}/P-1").status_code == 403
    assert step(decide(doctor)) is None and doctor.delete(f"{URL}/P-1").status_code == 204


def test_t19_network_is_off_by_default(bundle, risk_file, tmp_path, monkeypatch):
    monkeypatch.setattr(access, "lan_address", lambda: ADDRESS)
    service = create_app(bundle, tmp_path / "p.db", risk_file)
    phone = TestClient(service, base_url=f"http://{ADDRESS}:8000", client=("192.168.7.20", 1))
    assert phone.get("/join").status_code == 400 and local(service).post(DEVICES + "/invite", json={"role": "nurse"}).status_code == 409


def test_t19_phone_cannot_pretend_to_be_the_computer(network):
    _, new_phone = network
    assert new_phone().get(URL, headers={"Host": "localhost"}).status_code == 400


def test_t19_other_site_cannot_send(client):
    add(client)
    assert client.post(f"{URL}/P-1/visits", headers={"Origin": "http://evil.example"}).status_code == 403
    assert client.get(URL, headers={"Origin": "http://localhost"}).status_code == 200


# T20: retina check
@pytest.fixture
def retina(app):
    def answer(value):
        app.state.retina_check = lambda image: value
    yield answer
    app.state.retina_check = None


def test_t20_other_picture_gets_no_grade(client, retina):
    retina(False)
    add(client, known=True), measure(client)
    assert photo(client, "OD").json()["error"]["code"] == "not_retina"
    assert client.post("/api/v1/predict", files={"image": ("cat.png", fundus())}).status_code == 422
    assert client.get(f"{URL}/P-1").json()["visit"]["eyes"] == {}


def test_t20_photo_finds_its_kind(client, retina, monkeypatch):
    add(client)
    monkeypatch.setattr(reading, "read_photo", lambda data: None)
    retina(True)
    assert read(client).json() == {"kind": "eye"}
    retina(False)
    assert read(client).json() == {"kind": "unknown"}
