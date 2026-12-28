"""Patient cards in one local SQLite file. A patient has a code and no name. The file is never in Git."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS patients (
  id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE COLLATE NOCASE, sex TEXT NOT NULL, birth_year INTEGER NOT NULL,
  diabetes_known INTEGER NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS visits (
  id INTEGER PRIMARY KEY, patient_id INTEGER NOT NULL REFERENCES patients ON DELETE CASCADE,
  diabetes_known INTEGER NOT NULL, created_at TEXT NOT NULL,
  measurements TEXT, risk TEXT, decision TEXT, lab TEXT);
CREATE TABLE IF NOT EXISTS blood_tests (
  id INTEGER PRIMARY KEY, visit_id INTEGER NOT NULL REFERENCES visits ON DELETE CASCADE,
  hba1c REAL NOT NULL, created_at TEXT NOT NULL, taken_on TEXT);
CREATE TABLE IF NOT EXISTS eyes (
  id INTEGER PRIMARY KEY, visit_id INTEGER NOT NULL REFERENCES visits ON DELETE CASCADE,
  eye TEXT NOT NULL CHECK (eye IN ('OD', 'OS')), result TEXT NOT NULL, image BLOB NOT NULL, heatmap BLOB,
  created_at TEXT NOT NULL, UNIQUE (visit_id, eye));
"""


JSON_COLUMNS = ("measurements", "risk", "decision", "lab")


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def add_new_columns(db) -> None:
    """A database made by version 0.3.0 has no lab sheets and no dates of the blood tests."""
    for table, column in (("visits", "lab"), ("blood_tests", "taken_on")):
        if column not in [row["name"] for row in db.execute(f"PRAGMA table_info({table})")]:
            db.execute(f"ALTER TABLE {table} ADD COLUMN {column} TEXT")


class Storage:
    def __init__(self, path: Path):
        self.path = Path(path)

    @contextmanager
    def open(self):
        """One connection per request. Everything inside is saved together or not at all."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path, isolation_level=None, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys = ON")
            db.execute("PRAGMA secure_delete = ON")  # deleted images are overwritten with zeros in the file
            db.executescript(SCHEMA)
            add_new_columns(db)
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.execute("COMMIT")
        except BaseException:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise
        finally:
            db.close()


def add_visit(db, patient) -> None:
    db.execute("INSERT INTO visits (patient_id, diabetes_known, created_at) VALUES (?, ?, ?)",
               (patient["id"], patient["diabetes_known"], now()))


def add_patient(db, code: str, sex: str, birth_year: int, diabetes_known: bool) -> None:
    db.execute("INSERT INTO patients (code, sex, birth_year, diabetes_known, created_at) VALUES (?, ?, ?, ?, ?)",
               (code, sex, birth_year, int(diabetes_known), now()))
    add_visit(db, find_patient(db, code))


def find_patient(db, code: str):
    return db.execute("SELECT * FROM patients WHERE code = ?", (code,)).fetchone()


def find_visits(db, patient_id: int) -> list:
    """The newest visit is first."""
    return db.execute("SELECT * FROM visits WHERE patient_id = ? ORDER BY id DESC", (patient_id,)).fetchall()


def read_visit(db, row) -> dict:
    """All data of one visit without the images."""
    tests = db.execute("SELECT hba1c, taken_on FROM blood_tests WHERE visit_id = ? ORDER BY id", (row["id"],)).fetchall()
    eyes = db.execute("SELECT eye, result, created_at FROM eyes WHERE visit_id = ?", (row["id"],)).fetchall()
    visit = {k: json.loads(row[k]) if row[k] else None for k in JSON_COLUMNS}
    return {"id": row["id"], "created_at": row["created_at"], "diabetes_known": bool(row["diabetes_known"]), **visit,
            "blood_tests": [t["hba1c"] for t in tests], "blood_dates": [t["taken_on"] for t in tests],
            "eyes": {e["eye"]: {**json.loads(e["result"]), "created_at": e["created_at"]} for e in eyes}}


def save_json(db, visit_id: int, column: str, value: dict | None) -> None:
    assert column in JSON_COLUMNS
    db.execute(f"UPDATE visits SET {column} = ? WHERE id = ?", (json.dumps(value) if value else None, visit_id))


def save_eye(db, visit_id: int, eye: str, result: dict, image: bytes, heatmap: bytes | None) -> None:
    db.execute("INSERT OR REPLACE INTO eyes (visit_id, eye, result, image, heatmap, created_at) VALUES (?, ?, ?, ?, ?, ?)",
               (visit_id, eye, json.dumps(result), image, heatmap, now()))
