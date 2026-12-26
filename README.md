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

1. Принимает снимок глазного дна.
2. Определяет стадию ДР по шкале ICDR (0 — нет, 1 — лёгкая, 2 — умеренная, 3 — тяжёлая непролиферативная, 4 — пролиферативная).
3. Вычисляет исследовательский флаг DR ≥ 2: score = p2+p3+p4, флаг по порогу, выбранному на calibration. Это не полное клиническое решение о направлении.
4. Показывает уверенность с оценкой калибровки и карту Grad-CAM для анализа ответа.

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

**В scope:** градация ДР (5 классов) и бинарное решение referable DR; кросс-датасетная проверка; калибровка; Grad-CAM; веб-сервис.
**Вне scope:** сегментация поражений, другие патологии (глаукома, ВМД), мобильное приложение, доменная адаптация.

**Статус (26 декабря 2026):** работает proof of concept: сервис, страница и первая модель EfficientNet-B0. QWK на внутреннем тесте APTOS 2019 — 0.852 (95% ДИ 0.816–0.885). Внешней проверки, Docker и CI пока нет. Результаты и известные проблемы — [docs/results/](docs/results/README.md).

## Технологии

Python, PyTorch (+ timm), FastAPI, pytest. Docker запланирован на спринт 6. Решения записаны в [docs/adr/](docs/adr/).

## Структура репозитория

```
src/dr_assistant/   исходный код (данные, модели, обучение, сервис)
tests/              тесты
notebooks/          разведочный анализ и эксперименты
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
DR_BUNDLE=runs/efficientnet_b0_s42 .venv/bin/uvicorn dr_assistant.api:app --app-dir src
```

Страница откроется на http://127.0.0.1:8000. Без обученной модели сервис отвечает 503.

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
