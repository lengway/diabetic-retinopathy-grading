"""Numbers from a photo or a PDF of a printed lab sheet.

The text is found by a small program for macOS (tools/mac_reader.swift, offline). This file only looks for known tests
in the found text. Nothing is saved here, and a person checks every number before it is saved.
A number is given only if three readings of the photo agree and the value is possible. If not, the field stays empty.
"""
import base64
import io
import json
import os
import re
import subprocess
from datetime import date

import numpy as np
from PIL import Image

READER = os.environ.get("DR_READER", "runs/mac_reader")
# Lowest and highest possible values. A lost comma (71 and not 7,1) or another unit (mg/dL) falls out of these limits.
TESTS = {
    "hba1c": ("HbA1c", "%", 3, 20), "glucose": ("Glucose, fasting", "mmol/L", 1, 50),
    "cholesterol": ("Total cholesterol", "mmol/L", 1, 20), "ldl": ("LDL cholesterol", "mmol/L", 0.2, 15),
    "hdl": ("HDL cholesterol", "mmol/L", 0.2, 5), "triglycerides": ("Triglycerides", "mmol/L", 0.1, 60),
    "creatinine": ("Creatinine", "µmol/L", 20, 2000), "egfr": ("eGFR, kidneys", "mL/min", 1, 200),
    "haemoglobin": ("Haemoglobin", "g/L", 30, 250),
}
# Russian and Latin letters that look the same are often mixed by text recognition, so both sides become Latin.
SHARP = 0.4  # chosen on drawn sheets: readable ones had 0.47 or more, blurred ones 0.36 or less
SAME = str.maketrans("авсенкмортхуё", "abcehkmoptxye")


def fold(text: str) -> str:
    return text.lower().translate(SAME)


# The order matters: "гликированный гемоглобин" is checked before "гемоглобин", LDL and HDL before cholesterol.
NAMES = [(key, re.compile(fold(pattern))) for key, pattern in [
    ("hba1c", r"hba[1li|]c|гликированн|гликозилированн|glycated|glycosylated"),
    ("ldl", r"лпнп|\bldl|низкой плотн"), ("hdl", r"лпвп|\bhdl|высокой плотн"),
    ("cholesterol", r"холестерин общий|общий холестерин|^холестерин$|total cholesterol|cholesterol,? total|^cholesterol$"),
    ("triglycerides", r"триглицерид|triglycerid"), ("creatinine", r"^креатинин|^creatinine"),
    ("egfr", r"\bскф|egfr|\bgfr|ckd.?epi"), ("glucose", r"^глюкоза|^glucose"), ("haemoglobin", r"^гемоглобин|^ha?emoglobin"),
]]
# Another material or another kind of the same test
OTHER = re.compile(fold(r"моч[аеи]|urine|средн|average|нагрузк|после еды|эритроцит|cell"))
NUMBER = re.compile(r"(?<![\w.,])\d{1,4}(?:[.,]\d{1,3})?(?![\w.,])")  # a whole word: "8,6O" must not become 8
RANGE = re.compile(r"(\d+(?:[.,]\d+)?)\s*[-–—]\s*(\d+(?:[.,]\d+)?)|([<>≤≥])\s*(\d+(?:[.,]\d+)?)")
DATE = re.compile(r"\b(\d{1,2})[./-](\d{1,2})[./-](20\d\d)\b")


class ReaderUnavailable(Exception):
    pass


def run_reader(mode: str, data: bytes) -> bytes:
    try:
        done = subprocess.run([READER, mode], input=data, capture_output=True, timeout=90)
    except (OSError, subprocess.TimeoutExpired):
        raise ReaderUnavailable from None
    if done.returncode:
        raise ReaderUnavailable
    return done.stdout


def to_float(text: str) -> float:
    return float(text.replace(",", "."))


def make_rows(lines: list[dict]) -> list[list[dict]]:
    """Boxes at the same height are one row of the table, from left to right."""
    rows = []
    for line in sorted(lines, key=lambda b: b["y"] + b["h"] / 2):
        middle = line["y"] + line["h"] / 2
        if rows and abs(rows[-1][0]["y"] + rows[-1][0]["h"] / 2 - middle) < 0.6 * min(line["h"], rows[-1][0]["h"]):
            rows[-1].append(line)
        else:
            rows.append([line])
    return [sorted(row, key=lambda b: b["x"]) for row in rows]


def find_test(name: str) -> str | None:
    name = fold(name).strip(" *•.-")
    key = next((k for k, pattern in NAMES if pattern.search(name)), None)
    return None if key and OTHER.search(name) else key


def tail_after_name(row: list[dict], i: int) -> list[dict]:
    """Boxes after the name. Sometimes the name and the number are one box, then the rest of this box is used too."""
    text = re.sub(r"\([^)]*\)", " ", row[i]["text"])
    text = re.sub(r"(?i)[hн][bв][aа][1li|][cс]", " ", text)
    rest = re.search(r"\s\d.*$", text)
    return ([{**row[i], "text": rest.group()}] if rest else []) + row[i + 1:]


def result_column(rows) -> float | None:
    for row in rows:
        for box in row:
            if re.match(fold(r"результат|result"), fold(box["text"]).strip()):
                return box["x"]
    return None


def first_number(text: str) -> float | None:
    """A result starts its box. A normal range (4,0 - 6,0), a limit (< 5,2) and a unit (mL/min/1,73) are not results."""
    text = text.strip(" *|")
    match = NUMBER.match(text)
    return None if match is None or RANGE.match(text) or re.match(r"1[.,]73", text) else to_float(match.group())


def value_box(tail: list[dict], column: float | None) -> dict | None:
    """The first number after the name. If the table has the title "Result", it must be under this title."""
    if column is not None:
        tail = [b for b in tail if abs(b["x"] - column) < 0.1 or b["x"] < column < b["x"] + b["w"]]
    return next((b for b in tail if first_number(b["text"]) is not None), None)


def agrees(value: float, box: dict, checks: list[list[dict]]) -> bool:
    """Every other reading has the same number at the same place."""
    middle = box["y"] + box["h"] / 2
    return all(any(value == to_float(n) for b in lines if b["y"] < middle < b["y"] + b["h"]
                   and b["x"] < box["x"] + box["w"] and box["x"] < b["x"] + b["w"] for n in NUMBER.findall(b["text"])) for lines in checks)


def read_lab(view: dict) -> dict | None:
    rows = make_rows(view["first"])
    column, found = result_column(rows), {}
    for row in rows:
        for i, box in enumerate(row):
            key = find_test(box["text"])
            if key is None:
                continue
            tail = tail_after_name(row, i)
            place = value_box(tail, column)
            _, _, lowest, highest = TESTS[key]
            value = first_number(place["text"]) if place else None
            if value is not None and not (lowest <= value <= highest and agrees(value, place, view["checks"])):
                value = None
            after = " ".join(b["text"] for b in tail if place is None or b["x"] >= place["x"])
            low, high = read_range(after, highest)
            item = {"name": key, "value": value, "low": low, "high": high, "x": place["x"] + place["w"] / 2 if place else column or 0.55,
                    "top": min(b["y"] for b in row), "bottom": max(b["y"] + b["h"] for b in row)}
            if key in found and found[key]["value"] != value:
                item["value"] = None  # the same test twice with different numbers: a person decides
            found[key] = item
            break
    if not found:
        return None
    text = " \n ".join(b["text"] for row in rows for b in row)
    return {"values": sorted(found.values(), key=lambda v: v["top"]), **read_head(text)}


def read_range(text: str, highest: float) -> tuple:
    match = RANGE.search(text)
    if not match:
        return None, None
    low, high, sign, limit = match.groups()
    if sign:
        limit = to_float(limit)
        pair = (None, limit) if sign in "<≤" else (limit, None)
    else:
        pair = (to_float(low), to_float(high))
    good = all(v is None or v <= highest * 2 for v in pair) and (None in pair or pair[0] < pair[1])
    return pair if good else (None, None)


def read_head(text: str) -> dict:
    """Date, sex and age to compare with the card. The name and the ID number are not returned."""
    out = {"taken_on": None, "sex": None, "age": None, "birth_year": None}
    plain = fold(text)
    for line in text.split("\n"):
        if re.search(fold(r"взяти|забор|collected|sampl"), fold(line)) and (m := DATE.search(line)):
            try:
                day = date(int(m[3]), int(m[2]), int(m[1]))
            except ValueError:
                continue
            out["taken_on"] = day.isoformat() if day <= date.today() else None
            break
    if m := re.search(fold(r"(?:\bпол|\bsex|\bgender)\s*:?\s*(муж|жен|м\b|ж\b|male|female|m\b|f\b)"), plain):
        out["sex"] = "female" if m[1][0] in "жf" else "male"
    if m := re.search(fold(r"(?:возраст|\bage)\s*:?\s*(\d{1,3})\b"), plain):
        out["age"] = int(m[1])
    if m := re.search(fold(r"(?:рождения|\bbirth|\bдр)\s*:?\s*") + r"\d{1,2}[./-]\d{1,2}[./-]((?:19|20)\d\d)", plain):
        out["birth_year"] = int(m[1])
    return out


def sharpness(image: Image.Image, lines: list[dict]) -> float:
    """How steep the edges of the letters are: the largest step between neighbour pixels / the change over 8 pixels.

    The picture is first reduced so that the text is 24 pixels high, so a large photo and a small one are comparable.
    """
    height = float(np.median([b["h"] for b in lines])) * image.height
    k = min(1, 24 / max(height, 1))
    grey = np.asarray(image.convert("L").resize((max(16, int(image.width * k)), max(16, int(image.height * k)))), float)
    step, wide = np.abs(np.diff(grey, axis=1)), np.abs(grey[:, 8:] - grey[:, :-8])
    largest = np.maximum.reduce([step[:, i:step.shape[1] - 7 + i] for i in range(8)])
    edges = (wide >= np.percentile(wide, 98)) & (wide > 25)
    return float(np.median(largest[edges] / wide[edges])) if edges.any() else 0.0


def crop(image: Image.Image, values: list[dict]) -> str:
    """Only the part with the table goes back to the screen, so the name of the patient is usually cut off."""
    margin = 0.02
    top, bottom = max(0, values[0]["top"] - margin), min(1, max(v["bottom"] for v in values) + margin)
    part = image.crop((0, int(top * image.height), image.width, int(bottom * image.height)))
    part.thumbnail((1200, 1200))
    buffer = io.BytesIO()
    part.convert("RGB").save(buffer, "JPEG", quality=85)
    for v in values:  # the place of the row inside the cropped part, from 0 to 1
        v["top"], v["bottom"] = (round((v[k] - top) / (bottom - top), 4) for k in ("top", "bottom"))
    return base64.b64encode(buffer.getvalue()).decode()


def read_photo(data: bytes) -> dict | None:
    """The numbers of a lab sheet, "blurred", or None if it is not a lab sheet."""
    views = json.loads(run_reader("read", data))["views"]
    sheets = [(s, v) for v in views if (s := read_lab(v))]
    if not sheets:
        return None

    def score(pair):
        return sum(x["value"] is not None for x in pair[0]["values"]), len(pair[0]["values"])
    sheet, view = max(sheets, key=score)  # the page made flat is first, so it wins if the scores are equal
    picture = Image.open(io.BytesIO(base64.b64decode(view["image"])))
    if sharpness(picture, view["first"]) < SHARP:
        return {"kind": "blurred"}
    return {"kind": "lab", **sheet, "image": crop(picture, sheet["values"])}
