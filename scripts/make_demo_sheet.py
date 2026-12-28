"""An invented lab sheet for the demo patient P-014 (male, 47): demo/lab_sheet.jpg and a blurred copy."""
import random
from datetime import date, timedelta

from PIL import Image, ImageDraw, ImageFilter
from make_lab_sheets import distort, font

page = Image.new("RGB", (1240, 1754), "white")
d = ImageDraw.Draw(page)
day = (date.today() - timedelta(days=4)).strftime("%d.%m.%Y")
for y, size, text in ((60, 38, "Лаборатория «Пример»"), (130, 25, "Пациент: ТЕСТОВ ТЕСТ   ИИН: 000000000000"),
                      (170, 25, f"Дата взятия: {day}   Пол: М   Возраст: 47"), (1200, 22, "Выдуманный бланк для демонстрации. Invented sheet for a demo.")):
    d.text((80, y), text, font=font(size), fill="black")
rows = [("Исследование", "Результат", "Ед. изм.", "Референс"), ("Гликированный гемоглобин (HbA1c)", "7,1", "%", "4,0 - 6,0"),
        ("Глюкоза (натощак)", "7,8", "ммоль/л", "4,1 - 5,9"), ("Холестерин общий", "6,2", "ммоль/л", "< 5,2"), ("Холестерин ЛПНП", "4,05", "ммоль/л", "< 3,0"),
        ("Креатинин", "98", "мкмоль/л", "62 - 106"), ("Гемоглобин", "141", "г/л", "130 - 160")]
for i, row in enumerate(rows):
    for x, text in zip((80, 640, 800, 1010), row):
        d.text((x, 270 + i * 60), text, font=font(26), fill="black")
    d.line((70, 314 + i * 60, 1170, 314 + i * 60), fill="#aaa")
photo = distort(page, 1, random.Random(3))
photo.save("demo/lab_sheet.jpg", quality=80)
photo.filter(ImageFilter.GaussianBlur(4)).save("demo/lab_sheet_blurred.jpg", quality=70)
