# DR Grading Assistant

**Разработка интеллектуального ассистента для градации диабетической ретинопатии по снимкам глазного дна**

Дипломный проект, Astana IT University, Software Engineering.

> Исследовательский прототип. Не является медицинским изделием и не предназначен для постановки диагноза.

## Проблема

По данным IDF Diabetes Atlas (11-е изд., 2025), в 2024 году диабет был у ~589 млн взрослых 20–79 лет, а к 2050 году прогнозируется ~853 млн; 43% не знают о своём диагнозе. Диабетическая ретинопатия (ДР) развивается примерно у 22% людей с диабетом (Teo et al., *Ophthalmology*, 2021) и на ранних стадиях протекает бессимптомно. Скрининг по снимкам глазного дна требует времени офтальмолога, которых не хватает, особенно вне крупных городов.

## Пользователи

- врач-офтальмолог / врач общей практики, проводящий скрининг;
- оператор фундус-камеры в клинике или скрининговом пункте.

## Сценарий системы

1. Медсестра создаёт карточку пациента (код вместо имени) и вносит измерения.
2. Если диабет ещё не диагностирован, модель оценивает риск повышенного сахара. При высоком риске система предлагает анализ крови.
3. Результаты анализа вводятся вручную или читаются с фото бланка. Числа всегда проверяет человек.
4. При диабете загружаются снимки обоих глаз. Для каждого система определяет стадию ДР по шкале ICDR (0 — нет, 1 — лёгкая, 2 — умеренная, 3 — тяжёлая непролиферативная, 4 — пролиферативная), показывает уверенность, флаг DR ≥ 2 и карту Grad-CAM.
5. Врач видит всё на одном экране, подтверждает или меняет стадию и принимает решение. Система сама диагноз и лечение не пишет.

Один снимок можно проверить и без карточки: страница `/single`, она ничего не сохраняет.

## Ожидаемые результаты

- модель градации ДР, обученная на открытых датасетах (APTOS 2019, EyePACS) и проверенная на внешних (IDRiD, Messidor-2);
- отчёт о кросс-датасетной обобщаемости и калибровке;
- веб-сервис: загрузка снимка → стадия, уверенность, тепловая карта, рекомендация;
- документация: требования, архитектура, план верификации.

## Участники

| Роль | Имя |
|------|-----|
| Автор | Кутбеев Роман Владимирович, SE-2404 |
| Научный руководитель | Турарова Маржан Кабдыкалиевна |

## Scope и статус

**В scope:** градация ДР (5 классов) и бинарное решение referable DR; кросс-датасетная проверка; калибровка; Grad-CAM; веб-сервис с карточкой пациента; риск повышенного сахара по измерениям; работа с телефона и планшета в браузере. Расширение от 26 декабря ещё не согласовано с руководителем.
**Вне scope:** сегментация поражений, другие патологии (глаукома, ВМД), отдельное мобильное приложение, доменная адаптация.

**Статус (28 декабря 2026):** работает весь путь пациента, 115 тестов. Модель сетчатки: QWK 0.852 на внутреннем тесте APTOS 2019 (95% ДИ 0.816–0.885), стадию 4 узнаёт плохо. Модель риска: AUROC 0.731 на NHANES 2021–2023. Чтение бланков проверено только на нарисованных фото. Внешней проверки, Docker и CI пока нет. Результаты и известные проблемы — [docs/results/](docs/results/README.md).

## Технологии

Python, PyTorch (+ timm), FastAPI, SQLite, pytest, Swift (чтение текста на macOS). Docker запланирован на спринт 9. Решения записаны в [docs/adr/](docs/adr/).

## Структура репозитория

```
src/dr_assistant/   исходный код (данные, модели, обучение, сервис)
tests/              тесты
notebooks/          разведочный анализ и эксперименты
tools/              программа на Swift для чтения текста с фото (macOS)
scripts/            замер времени ответа, проверка тепловых карт, сборка документов
demo/               снимки со свободной лицензией для демонстрации
configs/            примеры конфигураций (без секретов)
docs/               proposal, обзор литературы, сравнения, требования, ADR, встречи
diagrams/src/       исходники диаграмм (PlantUML / Mermaid)
diagrams/export/    экспорт диаграмм (PNG / SVG)
data/               локальные данные (в git не попадают, см. data/README.md)
```

## Ссылки

- Задачи: [YouTrack, проект DIP](https://diabeticretinopathygrading.youtrack.cloud/projects/DIP)
- Документация: [docs/](docs/)

## Запуск

Python 3.12. Датасет APTOS 2019 нужно скачать самому с [Kaggle](https://www.kaggle.com/competitions/aptos2019-blindness-detection) после принятия правил. Архив кладётся в `data/aptos2019/`. Данные и веса в git не попадают.

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
export PYTHONPATH=src
.venv/bin/python -m pytest                                            # тесты, датасет не нужен
.venv/bin/python -m dr_assistant.data configs/baseline.yaml           # подготовка снимков и разбиение
.venv/bin/python -m dr_assistant.train configs/baseline.yaml          # обучение, ~11 минут на Apple M5
.venv/bin/python -m dr_assistant.evaluate configs/baseline.yaml       # калибровка, порог, тест, bundle.json
```

Модель риска, проверка «это сетчатка» и чтение бланков. Файлы NHANES (CDC, общественное достояние) скачиваются с [сайта CDC](https://wwwn.cdc.gov/nchs/nhanes/) в `data/nhanes/`, таблицы и годы — в `src/dr_assistant/risk_train.py`.

```bash
.venv/bin/python -m dr_assistant.risk_train data/nhanes runs/risk     # runs/risk/risk.json
.venv/bin/python -m dr_assistant.retina_check data/aptos2019/aptos2019-blindness-detection.zip runs/retina_check.pt
swiftc -O tools/mac_reader.swift -o runs/mac_reader                   # только macOS
```

Запуск сервиса:

```bash
DR_BUNDLE=runs/efficientnet_b0_s42 .venv/bin/uvicorn dr_assistant.api:app --app-dir src
.venv/bin/python scripts/demo_patients.py http://localhost:8000       # выдуманные пациенты, во втором терминале
```

Страница откроется на http://127.0.0.1:8000. Без модели сетчатки оценка глаз отвечает 503. Карточки лежат в `data/app/patients.db`. Другие пути задаются переменными `DR_DB`, `DR_RISK`, `DR_RETINA_CHECK`, `DR_READER`.

### Телефон и планшет

По умолчанию сервис отвечает только своему компьютеру. Чтобы подключить телефон, запустите его так и нажмите на странице «Connect a phone»:

```bash
DR_LAN=1 DR_BUNDLE=runs/efficientnet_b0_s42 .venv/bin/uvicorn dr_assistant.api:app --app-dir src --host 0.0.0.0
```

Соединение не шифруется. Используйте свою точку доступа и только выдуманных пациентов.

## Процесс

- `main` — проверенная база; изменения через ветки и Pull Request.
- Ветка: `DIP-<N>-<кратко>`, коммит: `DIP-<N>: <что сделано>`.
- Теги предзащит: `pre-defense-1`, `pre-defense-2`, `final-pre-defense`.

## Пакет апробации на 20.10.2026

Документы и их фактическая готовность: [docs/README.md](docs/README.md). Единый отчёт и PDF со скриншотами: [output/pdf/](output/pdf/). Данные для формы и незакрытые условия: [docs/submission/](docs/submission/).

Готовы проекты аналитических и проектных документов. На 20.10.2026 пользовательские беседы, EDA, обучение и новый отзыв руководителя не были подтверждены, приложение не было реализовано.

Пересборка PDF: `python3 scripts/build_submission.py` (Python 3.10+, reportlab, Pillow, шрифты Arial на macOS). Диаграммы и макеты: `python3 scripts/build_visuals.py`. Проверка: `python3 scripts/check_package.py`.

## English Submission - 24 October 2026

- [Probationary period report](output/pdf/Probationary_Report_Kutbeyev_EN_2026-10-24.pdf)
- [YouTrack board and all 14 issues](output/pdf/YouTrack_Kutbeyev_EN_2026-10-24.pdf)
- [English documentation index](docs/README.md)

The report, diagrams, mockups, YouTrack issue titles/descriptions and board labels are in English.
