"""Create invented patients for a demo. The service must be running. Existing cards are not changed.

Run: python scripts/demo_patients.py http://localhost:8000
"""
import sys
from datetime import date, timedelta
from pathlib import Path

import httpx

DEMO = Path(__file__).resolve().parents[1] / "demo"
URL = sys.argv[1] + "/api/v1/patients"
client = httpx.Client(timeout=60)


def send(method, path, **kwargs):
    response = client.request(method, URL + path, **kwargs)
    response.raise_for_status()


def patient(code, sex, age, known, m=None, blood=(), eyes=(), lab=()):
    if client.get(f"{URL}/{code}").status_code == 200:
        return print(code, "already exists")
    send("POST", "", json={"code": code, "sex": sex, "birth_year": date.today().year - age, "diabetes_known": known})
    if m:
        names = ("systolic", "diastolic", "height_cm", "weight_kg", "waist_cm", "bp_medicine", "smoker")
        send("PUT", f"/{code}/measurements", json=dict(zip(names, m)))
    for value in blood:
        send("POST", f"/{code}/blood-tests", json={"hba1c": value, "taken_on": (date.today() - timedelta(days=4)).isoformat()})
    for eye, name in eyes:
        send("PUT", f"/{code}/eyes/{eye}", files={"image": (DEMO / name).read_bytes()})
    if lab:  # name, value, lowest and highest normal value
        send("POST", f"/{code}/lab-sheet", json={"taken_on": (date.today() - timedelta(days=4)).isoformat(),
             "values": [dict(zip(("name", "value", "low", "high"), x)) for x in lab]})
    print(code, "created")


patient("P-052", "male", 44, False)
patient("P-033", "female", 28, False, (112, 72, 168, 60, 72, False, False))
patient("P-040", "male", 62, False, (152, 94, 174, 101, 113, True, True), blood=[7.1])
patient("P-014", "male", 47, False, (146, 92, 178, 99, 108, False, True))
patient("P-060", "female", 52, True, (134, 84, 160, 78, 97, True, False))
patient("P-021", "female", 58, True, (138, 86, 162, 77, 98, True, False), eyes=[("OD", "background_retinopathy.jpg"), ("OS", "normal.jpg")],
        lab=[("hba1c", 8.2, 4, 6), ("glucose", 9.1, 4.1, 5.9), ("cholesterol", 5.6, None, 5.2), ("creatinine", 71, 44, 80), ("haemoglobin", 132, 120, 150)])
