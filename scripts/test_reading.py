"""How well are the numbers read? Run: PYTHONPATH=src python scripts/test_reading.py runs/reading_test/answers.json <folder with photos> [out.json]

right: the number is the same. empty: the field is left for a person. wrong: another number, the only dangerous case.
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from dr_assistant import reading

answers = json.loads(Path(sys.argv[1]).read_text())
groups, wrong, not_found = defaultdict(Counter), [], []
for path in sorted(p for p in Path(sys.argv[2]).iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png")):
    data = path.read_bytes()
    group = path.stem.split("_")[0] if "_" in path.stem else "photos"
    drawn = re.fullmatch(r"(?:easy|normal|soft|hard)_(\d\d)", path.stem)
    text = " ".join(b["text"] for v in json.loads(reading.run_reader("read", data))["views"] for b in sum(v["checks"], v["first"]))
    number = drawn[1] if drawn else (m[1] if (m := re.search(r"[SЅ5]\s?-\s?(\d\d)\b", text)) else None)
    if number is None or f"S-{number}" not in answers:
        not_found.append(path.name)
        continue
    truth, sheet = answers[f"S-{number}"], reading.read_photo(data) or {}
    groups[group]["photos"] += 1
    groups[group]["refused_as_blurred"] += sheet.get("kind") == "blurred"
    found = {v["name"]: v["value"] for v in sheet.get("values", [])}
    for key in truth.keys() | found.keys():
        got, right = found.get(key), truth.get(key)
        result = "empty" if got is None else "right" if got == right else "wrong"
        groups[group][result] += 1
        if key == "hba1c":
            groups[group]["hba1c_" + result] += 1
        if result == "wrong":
            wrong.append([path.name, key, right, got])
result = {"groups": {g: dict(c) for g, c in groups.items()}, "wrong": wrong, "sheet_number_not_found": not_found}
print(json.dumps(result, indent=1))
if len(sys.argv) > 3:
    Path(sys.argv[3]).write_text(json.dumps(result, indent=1) + "\n")
