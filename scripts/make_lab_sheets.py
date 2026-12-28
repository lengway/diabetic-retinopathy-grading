"""Print set for the reading test: invented lab sheets in three layouts and the right answers.

Run: python scripts/make_lab_sheets.py runs/reading_test [seed, 42 by default]
It makes sheets.pdf (print it and take photos), answers.json and distorted copies of the sheets (drawn "photos").
Every sheet has a number, for example S-07, so the test finds the right answers by itself.
"""
import json
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONTS = "/System/Library/Fonts/Supplemental/"
# name in the app: Russian name, English name, unit, digits after the comma, lowest, highest, range on the sheet
TESTS = {
    "hba1c": ("Гликированный гемоглобин (HbA1c)", "HbA1c", "%", 1, 4.6, 11.5, "4,0 - 6,0"),
    "glucose": ("Глюкоза (натощак)", "Glucose (fasting)", "ммоль/л", 1, 3.9, 14.8, "4,1 - 5,9"),
    "cholesterol": ("Холестерин общий", "Total cholesterol", "ммоль/л", 2, 3.1, 8.9, "< 5,2"),
    "ldl": ("Холестерин ЛПНП", "LDL cholesterol", "ммоль/л", 2, 1.2, 6.1, "< 3,0"),
    "hdl": ("Холестерин ЛПВП", "HDL cholesterol", "ммоль/л", 2, 0.7, 2.4, "> 1,0"),
    "triglycerides": ("Триглицериды", "Triglycerides", "ммоль/л", 2, 0.5, 5.6, "< 1,7"),
    "creatinine": ("Креатинин", "Creatinine", "мкмоль/л", 0, 48, 180, "62 - 106"),
    "egfr": ("СКФ (CKD-EPI)", "eGFR (CKD-EPI)", "мл/мин/1,73м²", 0, 28, 118, "> 90"),
    "haemoglobin": ("Гемоглобин", "Haemoglobin", "г/л", 0, 88, 172, "130 - 160"),
}
ENGLISH_UNITS = {"ммоль/л": "mmol/L", "мкмоль/л": "µmol/L", "мл/мин/1,73м²": "mL/min/1.73m²", "г/л": "g/L", "%": "%"}
# Rows that must not be taken for the tests above
TRAPS = [("Глюкоза (моча)", "Glucose (urine)", "0,8", "ммоль/л", "0,0 - 0,8"), ("Средний объем эритроцита", "Mean cell volume", "88,4", "фл", "80 - 100"),
         ("Лейкоциты", "Leukocytes", "6,4", "10^9/л", "4,0 - 9,0")]


def font(size, name="Arial"):
    return ImageFont.truetype(f"{FONTS}{name}.ttf", size)


def draw_sheet(number: int, rnd: random.Random) -> tuple[Image.Image, dict]:
    layout, english = number % 3, number % 6 == 5
    face = ["Arial", "Times New Roman", "Courier New"][layout]
    page = Image.new("RGB", (1240, 1754), "white")
    d = ImageDraw.Draw(page)
    d.text((80, 60), f"{'Laboratory' if english else 'Лаборатория'} «Пример»   S-{number:02d}", font=font(38, face), fill="black")
    age, sex = rnd.randint(25, 80), rnd.choice("MF" if english else "МЖ")
    d.text((80, 130), "Patient: TEST PERSON" if english else "Пациент: ТЕСТОВ ТЕСТ   ИИН: 000000000000", font=font(25, face), fill="black")
    day = f"{rnd.randint(1, 20):02d}.12.2026"
    d.text((80, 170), f"Collected: {day}   Sex: {sex}   Age: {age}" if english else f"Дата взятия: {day}   Пол: {sex}   Возраст: {age}", font=font(25, face), fill="black")
    columns = [(80, 640, 800, 1010), (80, 600, 760, 1000), (70, 670, 810, 1040)][layout]
    if layout != 2:  # the third layout has no titles
        for x, t in zip(columns, ("Test", "Result", "Unit", "Range") if english else ("Исследование", "Результат", "Ед. изм.", "Референс")):
            d.text((x, 260), t, font=font(25, face), fill="black")
    keys = ["hba1c"] + rnd.sample([k for k in TESTS if k != "hba1c"], rnd.randint(4, 8))
    rows = [(TESTS[k][1 if english else 0], f"{rnd.uniform(*TESTS[k][4:6]):.{TESTS[k][3]}f}", TESTS[k][2], TESTS[k][6], k) for k in keys]
    rows += [(t[1 if english else 0], t[2].replace(",", "."), t[3], t[4], None) for t in rnd.sample(TRAPS, 2)]
    rnd.shuffle(rows)
    truth = {}
    for i, (name, value, unit, normal, key) in enumerate(rows):
        y, shown = 320 + i * 56, value if english else value.replace(".", ",")
        for x, t in zip(columns, (name, shown, ENGLISH_UNITS.get(unit, unit) if english else unit, normal)):
            d.text((x, y), t, font=font(23 if layout == 2 else 25, face), fill="black")
        if layout == 0:
            d.line((70, y + 42, 1170, y + 42), fill="#aaa")
        if key:
            truth[key] = float(value)
    return page, truth


def distort(page: Image.Image, level: int, rnd: random.Random) -> Image.Image:
    """Something like a phone photo: another angle, a shadow, blur and JPEG."""
    w, h = page.size
    s = [0, 40, 70, 110][level]
    r = lambda: rnd.randint(-s, s // 3)
    table = rnd.choice(["#6b5a48", "#2f3a40", "#a39a8c"])
    photo = page.transform((w, h), Image.Transform.QUAD, (r(), r(), r(), h - r(), w - r(), h - r(), w - r(), r()), Image.Resampling.BICUBIC, fillcolor=table)
    photo = photo.rotate(rnd.uniform(-1, 1) * [1, 4, 6, 9][level], expand=True, resample=Image.Resampling.BICUBIC, fillcolor=table)
    shadow = Image.linear_gradient("L").rotate(rnd.choice([0, 90, 180, 270])).resize(photo.size).point(lambda v: 255 - int((255 - v) * [0.1, 0.45, 0.5, 0.6][level]))
    photo = Image.composite(photo, Image.new("RGB", photo.size, "#2a2420"), shadow)
    k = [1.4, 1.1, 0.95, 0.8][level]
    return photo.resize((int(photo.width * k), int(photo.height * k))).filter(ImageFilter.GaussianBlur([0.5, 1.1, 1.45, 1.8][level]))


if __name__ == "__main__":
    out, rnd = Path(sys.argv[1]), random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 42)
    (out / "drawn").mkdir(parents=True, exist_ok=True)
    pages, answers = [], {}
    for n in range(1, 31):
        page, answers[f"S-{n:02d}"] = draw_sheet(n, rnd)
        pages.append(page)
        for level, name in enumerate(("easy", "normal", "soft", "hard")):
            distort(page, level, rnd).save(out / "drawn" / f"{name}_{n:02d}.jpg", quality=[90, 70, 60, 45][level])
    pages[0].save(out / "sheets.pdf", save_all=True, append_images=pages[1:], resolution=150)
    (out / "answers.json").write_text(json.dumps(answers, indent=1))
