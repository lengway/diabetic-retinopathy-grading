"""Experiment: can the reader of macOS read a blood pressure monitor? The answer was no, so the app does not do it.

Run: PYTHONPATH=src python scripts/monitor_experiment.py runs/monitors [seed]. It draws 40 displays and reads them with a loose and a strict rule.
"""
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from dr_assistant import reading

SEGMENTS = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg"}


def digit(d, x, y, c, w, h, t, color):
    m = h // 2
    place = {"a": (x + t, y, x + w - t, y + t), "g": (x + t, y + m - t // 2, x + w - t, y + m + t // 2), "d": (x + t, y + h - t, x + w - t, y + h),
             "f": (x, y + t, x + t, y + m - t // 2), "b": (x + w - t, y + t, x + w, y + m - t // 2),
             "e": (x, y + m + t // 2, x + t, y + h - t), "c": (x + w - t, y + m + t // 2, x + w, y + h - t)}
    for s in SEGMENTS[c]:
        d.rectangle(place[s], fill=color)


out, rnd = Path(sys.argv[1]), random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 42)
out.mkdir(parents=True, exist_ok=True)
answers = {}
for n in range(1, 41):
    upper = rnd.randint(95, 195)
    lower, pulse = rnd.randint(50, min(120, upper - 25)), rnd.randint(50, 110)
    back, ink = rnd.choice([("#b9c4b4", "#1c241c"), ("#c8ccc4", "#30342e"), ("#101418", "#e8f4ff")])
    image = Image.new("RGB", (900, 1100), back)
    for row, (value, k) in enumerate(((upper, 1), (lower, 1), (pulse, 0.7))):
        w, h, t = int(110 * k), int(210 * k), int(rnd.choice((16, 22, 28)) * k)
        for i, c in enumerate(str(value).rjust(3)):
            if c != " ":
                digit(ImageDraw.Draw(image), int(800 - (3 - i) * 160 * k), 90 + row * 330, c, w, h, t, ink)
    photo = image.rotate(rnd.uniform(-6, 6), expand=True, fillcolor="#6d7276", resample=Image.Resampling.BICUBIC)
    photo.filter(ImageFilter.GaussianBlur(rnd.uniform(1, 4))).save(out / f"m_{n:02d}.jpg", quality=75)
    answers[f"m_{n:02d}.jpg"] = [upper, lower]


def pair(lines, strict):
    """Upper and lower pressure of one reading. Strict: three rows with even distances, so a lost row is noticed."""
    rows = sorted((b["y"] + b["h"] / 2, re.sub(r"\s", "", b["text"]) if strict else b["text"].strip()) for b in lines if b["h"] > 0.06)
    rows = [(y, int(t)) for y, t in rows if re.fullmatch(r"\d{2,3}", t)]
    if len(rows) < (3 if strict else 2):
        return None
    if strict and not 0.6 < (rows[1][0] - rows[0][0]) / max(rows[2][0] - rows[1][0], 1e-6) < 1.7:
        return None
    upper, lower = rows[0][1], rows[1][1]
    return (upper, lower) if 60 <= upper <= 260 and 30 <= lower <= 160 and upper > lower else None


count = {"loose": Counter(), "strict": Counter()}
for name, right in answers.items():
    views = json.loads(reading.run_reader("read", (out / name).read_bytes()))["views"]
    for rule in count:
        votes = Counter(p for v in views for lines in [v["first"], *v["checks"]] if (p := pair(lines, rule == "strict")))
        best, n = votes.most_common(1)[0] if votes else (None, 0)
        count[rule]["empty" if n < 2 else "right" if list(best) == right else "wrong"] += 1
result = {"displays": len(answers), **{k: dict(v) for k, v in count.items()}}
print(result)
Path("docs/results/monitor_reading.json").write_text(json.dumps(result, indent=1) + "\n")
