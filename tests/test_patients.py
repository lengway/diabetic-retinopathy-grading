"""Tests of the patient cards, the route and the risk model. IDs T11-T16 are from docs/verification-plan.md."""
import io
import json
import logging
from datetime import date, timedelta

import pytest
from PIL import Image

from dr_assistant.api import create_app
from dr_assistant.risk import FEATURES, RiskModel, to_features
from dr_assistant.route import blood_result, route
from conftest import local
from test_api import fundus

URL = "/api/v1/patients"
HEALTHY = {"systolic": 112, "diastolic": 72, "height_cm": 168, "weight_kg": 60, "waist_cm": 72, "bp_medicine": False, "smoker": False}
HEAVY = {**HEALTHY, "systolic": 146, "diastolic": 92, "weight_kg": 110, "waist_cm": 120}


@pytest.fixture(scope="module")
def risk_file(tmp_path_factory):
    """A small invented model: only weight matters. BMI 30 gives 50%."""
    path = tmp_path_factory.mktemp("risk") / "risk.json"
    path.write_text(json.dumps({"features": FEATURES, "coef": [0, 0, 1, 0, 0, 0, 0, 0], "intercept": 0,
                                "mean": [50, 0, 30, 0, 0, 0, 0, 0], "sd": [10, 1, 5, 1, 1, 1, 1, 1], "threshold": 0.5, "model_version": "test"}))
    return path


@pytest.fixture(scope="module")
def app(bundle, risk_file, tmp_path_factory):
    return create_app(bundle, tmp_path_factory.mktemp("db") / "patients.db", risk_file)


@pytest.fixture
def client(app, tmp_path):
    app.state.storage.path = tmp_path / "patients.db"  # an empty database for every test
    return local(app)


def add(client, code="P-1", known=False, age=50, **extra):
    return client.post(URL, json={"code": code, "sex": "female", "birth_year": date.today().year - age, "diabetes_known": known, **extra})


def measure(client, values=HEAVY, code="P-1"):
    return client.put(f"{URL}/{code}/measurements", json=values)


def blood(client, value, code="P-1", days_ago=0):
    return client.post(f"{URL}/{code}/blood-tests", json={"hba1c": value, "taken_on": (date.today() - timedelta(days=days_ago)).isoformat()})


def photo(client, eye, data=None, code="P-1"):
    return client.put(f"{URL}/{code}/eyes/{eye}", files={"image": ("eye.png", data or fundus())})


def decide(client, **values):
    return client.post(f"{URL}/P-1/decision", json={"diabetes": True, "next_step": "Visit in a month", **values})


def step(response):
    assert response.status_code in (200, 201), response.text
    return response.json()["visit"]["route"]["current"]


# T11: card
def test_t11_card(client):
    assert step(add(client)) == "measurements"
    assert add(client).status_code == 409 and add(client, "p-1").status_code == 409
    listed = client.get(URL).json()["patients"]
    assert [p["code"] for p in listed] == ["P-1"] and listed[0]["age"] == 50


@pytest.mark.parametrize("change", [{"code": "Ivan Ivanov"}, {"code": ""}, {"code": "../x"}, {"name": "Ivan"}, {"sex": "x"}, {"birth_year": 1800}, {"birth_year": 2999}])
def test_t11_wrong_card(client, change):
    response = client.post(URL, json={"code": "P-1", "sex": "male", "birth_year": 1970, "diabetes_known": False, **change})
    assert response.status_code == 422 and "Ivan" not in response.text
    assert client.get(URL).json()["patients"] == []


# T12: photos
def test_t12_eyes_are_separate(client):
    add(client, known=True)
    assert step(measure(client)) == "eyes"
    assert step(photo(client, "OD")) == "eyes"
    body = photo(client, "OS", fundus(size=(700, 480))).json()
    assert body["visit"]["route"]["current"] == "doctor" and set(body["visit"]["eyes"]) == {"OD", "OS"}
    visit, sizes = body["visit"]["id"], {}
    for eye in ("OD", "OS"):
        picture = client.get(f"{URL}/P-1/visits/{visit}/eyes/{eye}/image")
        assert picture.headers["cache-control"] == "no-store"
        sizes[eye] = Image.open(io.BytesIO(picture.content)).size
        assert client.get(f"{URL}/P-1/visits/{visit}/eyes/{eye}/heatmap").headers["content-type"] == "image/png"
    assert sizes == {"OD": (640, 480), "OS": (700, 480)}


def test_t12_bad_photo_is_not_saved(client):
    add(client, known=True)
    measure(client)
    assert photo(client, "OD", b"text").status_code == 415
    assert photo(client, "XX").status_code == 422
    assert client.get(f"{URL}/P-1").json()["visit"]["eyes"] == {}


def test_t12_photo_has_no_camera_data(client):
    add(client, known=True)
    measure(client)
    exif, buffer = Image.Exif(), io.BytesIO()
    exif[0x010E] = "Ivan Ivanov"
    Image.open(io.BytesIO(fundus())).save(buffer, "JPEG", exif=exif)
    assert b"Ivan" in buffer.getvalue()
    visit = photo(client, "OD", buffer.getvalue()).json()["visit"]["id"]
    assert b"Ivan" not in client.get(f"{URL}/P-1/visits/{visit}/eyes/OD/image").content


def test_t12_photo_belongs_to_the_patient(client):
    add(client, known=True)
    measure(client)
    visit = photo(client, "OD").json()["visit"]["id"]
    add(client, "P-2")
    assert client.get(f"{URL}/P-2/visits/{visit}/eyes/OD/image").status_code == 404


# T13: risk
def test_t13_risk(client):
    add(client)
    low = measure(client, HEALTHY).json()["visit"]
    assert low["risk"]["probability"] < 0.5 and low["route"]["current"] is None
    high = measure(client, HEAVY).json()["visit"]  # a mistake can be corrected before the next step
    assert high["risk"]["probability"] > 0.5 and high["route"]["current"] == "blood"
    assert high["risk"]["factors"][0]["name"] == "Weight and waist"


def test_t13_no_risk_if_diagnosed_or_young(client):
    add(client, known=True)
    assert measure(client).json()["visit"]["risk"] is None
    add(client, "P-2", age=15)
    young = measure(client, code="P-2").json()["visit"]
    assert young["risk"] is None and young["route"]["current"] == "blood"


def test_t13_formula(risk_file):
    features = to_features(95, "female", {**HEALTHY, "height_cm": 200, "weight_kg": 140})
    assert features["age"] == 80 and features["bmi"] == pytest.approx(35)
    assert RiskModel(risk_file).predict(features)["probability"] == pytest.approx(0.7311, abs=1e-4)


@pytest.mark.parametrize("change", [{"systolic": 20}, {"systolic": 80, "diastolic": 90}, {"height_cm": 1.7}, {"weight_kg": "a lot"}, {"hba1c": 6}])
def test_t13_wrong_measurements(client, change):
    add(client)
    assert measure(client, {**HEALTHY, **change}).status_code == 422
    assert client.get(f"{URL}/P-1").json()["visit"]["measurements"] is None


def test_t13_no_risk_model(bundle, tmp_path):
    client = local(create_app(bundle, tmp_path / "patients.db", tmp_path / "missing.json"))
    add(client)
    assert measure(client).status_code == 503
    assert client.get(f"{URL}/P-1").json()["visit"]["measurements"] is None


def test_t13_very_high_pressure(client):
    add(client)
    assert not measure(client, {**HEALTHY, "systolic": 179, "diastolic": 119}).json()["visit"]["pressure_alert"]
    assert measure(client, {**HEALTHY, "systolic": 180}).json()["visit"]["pressure_alert"]


# T14: deletion
def test_t14_nothing_is_left(client, app):
    add(client, "SECRET-CODE", known=True)
    measure(client, code="SECRET-CODE")
    visit = photo(client, "OD", code="SECRET-CODE").json()["visit"]["id"]
    image = client.get(f"{URL}/SECRET-CODE/visits/{visit}/eyes/OD/image").content
    part = image[len(image) // 2:][:200]
    assert part in app.state.storage.path.read_bytes()
    assert client.delete(f"{URL}/SECRET-CODE").status_code == 204
    assert client.get(f"{URL}/SECRET-CODE").status_code == 404
    with app.state.storage.open() as db:
        assert [db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("patients", "visits", "blood_tests", "eyes")] == [0] * 4
    left = app.state.storage.path.read_bytes()
    assert part not in left and b"SECRET-CODE" not in left


# T15: route
@pytest.mark.parametrize("tests,result", [([], "waiting"), ([5.6], "normal"), ([5.7], "prediabetes"), ([6.4], "prediabetes"),
                                          ([6.5], "repeat"), ([6.5, 6.5], "diabetes"), ([7.0, 6.4], "unclear"), ([7.0, 5.0], "unclear")])
def test_t15_blood_rules(tests, result):
    assert blood_result(tests) == result


@pytest.mark.parametrize("tests,current", [([5.6], None), ([5.7], "doctor"), ([6.5], "blood"), ([6.5, 6.6], "eyes"), ([6.5, 6.0], "doctor")])
def test_t15_after_blood(tests, current):
    visit = {"diabetes_known": False, "measurements": {}, "risk": {"high": True}, "blood_tests": tests, "eyes": {}, "decision": None}
    assert route(visit)["current"] == current


def test_t15_full_path_and_next_visit(client):
    add(client)
    assert step(measure(client)) == "blood"
    assert client.post(f"{URL}/P-1/visits").status_code == 409  # one open visit at a time
    assert step(blood(client, 7.0, days_ago=5)) == "blood" and step(blood(client, 6.8)) == "eyes"
    photo(client, "OD")
    assert step(photo(client, "OS")) == "doctor"
    assert decide(client).status_code == 422  # both grades are needed
    done = decide(client, grade_od=2, grade_os=0).json()
    assert done["visit"]["route"]["current"] is None and done["diabetes_known"]
    assert done["visit"]["decision"]["grade_od"] == 2 and done["visit"]["eyes"]["OD"]["grade"] in range(5)
    old = done["visit"]["id"]
    new = client.post(f"{URL}/P-1/visits").json()
    assert new["visit"]["diabetes_known"] and len(new["visits"]) == 2
    first = client.get(f"{URL}/P-1?visit={old}").json()["visit"]
    assert not first["diabetes_known"] and first["blood_tests"] == [7.0, 6.8] and not first["is_latest"]


def test_t15_steps_cannot_be_skipped(client):
    add(client)
    assert blood(client, 6.0).status_code == 409 and photo(client, "OD").status_code == 409 and decide(client).status_code == 409
    measure(client)
    blood(client, 6.0)
    assert measure(client).status_code == 409  # later data is saved
    assert decide(client, grade_od=1).status_code == 422  # no photos, so no grade
    assert step(decide(client, diabetes=False)) is None


def test_t15_diagnosis_cannot_be_removed(client):
    add(client, known=True)
    measure(client)
    photo(client, "OD"), photo(client, "OS")
    assert decide(client, diabetes=False, grade_od=0, grade_os=0).status_code == 422


# T16: protection
def test_t16_logs_have_no_patient_code(client, caplog):
    with caplog.at_level(logging.INFO, logger="dr_assistant"):
        add(client, "P-777")
        client.get(f"{URL}/P-777")
    assert "/patients/{code}" in caplog.text and "P-777" not in caplog.text


def test_t16_other_host_is_rejected(client):
    assert client.get(URL, headers={"Host": "evil.example"}).status_code == 400


def test_t16_page_never_inserts_user_text_as_html():
    from dr_assistant.api import STATIC
    script = (STATIC / "app.js").read_text()
    assert script.count("innerHTML") == 1 and 'person.innerHTML = PERSON(p.sex === "female");' in script
