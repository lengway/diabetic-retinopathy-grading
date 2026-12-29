# AI Use Log

This log records where generative AI was used in the project, what it was asked to do, and how the output was checked. It supports the AI Use Statement in the PA1 report. Required by the Capstone syllabus (academic integrity checklist).

Owner: Roman Vladimirovich Kutbeyev. Decisions on topic, scope, method and technology are the student's own, agreed with the supervisor.

## Tools

| Tool | Used for |
|---|---|
| Claude (Anthropic), via Claude Code | Repository scaffolding, drafting and editing documentation, source search and verification, diagram/PDF build scripts, PA1 report |
| OpenAI Codex | Assembling the approbation package (branch `codex/DIP-14-approbation-package`) |

## Log

| Date | Tool | Prompt (key wording / summary) | Output | How it was checked / what changed |
|---|---|---|---|---|
| 2026-10-13 | Claude Code | Create the repository skeleton per the school requirements; draft proposal and scope from the agreed project decision | DIP-1 skeleton, README, DIP-2 proposal | Scope and topic wording compared with the supervisor-approved title |
| 2026-10-14 | Claude Code | Draft the work plan with checkpoint schedule | DIP-12 work plan | Dates aligned with the school calendar |
| 2026-10-20 | Claude Code | Find and verify ≥ 12 sources (≥ 8 scientific) via DOI/PubMed/arXiv; compare 3–5 existing systems using primary documents; compare technology alternatives; draft requirements, diagrams, mockups, verification plan, risks | DIP-3 … DIP-12 documents | Each source opened at its DOI/PubMed/FDA page; numbers not found on the page were left out |
| 2026-10-20 … 24 | Codex / Claude Code | Assemble the approbation report and YouTrack evidence; translate to English | DIP-13/14 PDFs in `output/pdf/` | Screens and PDFs reviewed before upload |
| 2026-12-10/11 | Claude Code | "What needs to be done here and submit it" (PA1 brief attached); "the project is the diabetic retinopathy repo" | PA1 report (`PA1_Kutbeyev_SE-2404.docx`), this log | Trial figures for IDx-DR, EyeArt and AEYE-DS re-checked against FDA documents DEN180001, K200667, K240058; RETFound licence checked in its GitHub repository; IDRiD licence and size checked on IEEE DataPort |
| 2026-12-26 | Claude Code | "What is this about?" (PA2 brief attached), then "do the assignment" | Most of the first version of the code in `src/`, `tests/`, `scripts/`; PA2 documents in `docs/`; diagrams; draft of the PA2 report | 29 automatic tests; the split and the protocol were committed before training; laws read at zakon.uchet.kz; ISO clause names taken from public tables of contents |
| 2026-12-26 | Claude Code | Same task: prepare APTOS 2019, train and evaluate the first model, check the page in a browser | `docs/results/`, screenshots in the report | Metrics are computed by `evaluate.py` on real data; evaluation repeated with the same QWK; heatmap check found the black-border problem |
| 2026-12-26 | Claude Code | "Make the interface a bit nicer" | New layout of `src/dr_assistant/static/index.html`; API and model not changed | 29 tests; result, flag, error, keyboard focus and 375 px states checked in a browser |
| 2026-12-26 | Claude Code | "Diabetes risk from tabular data, a patient card, both eyes on one diagram with details by click"; "put everything into the plan" | Version 1.1 of `requirements.md`, `backlog.md`, `risk-register.md`, `sprint-plan.md` | PA3 and PA4 briefs read; hours recalculated; the overrun of the plan is written openly |
| 2026-12-26 | Claude Code | "Start sprint 4": error analysis, midterm report draft, demo script | `scripts/error_analysis.py`, `docs/results/error_analysis.json` | Run on the tune part only; the shape hint checked in three ways |
| 2026-12-28 | Claude Code | "Do it so that I can submit" (midterm) | Check for images below 224 pixels in `validation.py`, 3 tests, final midterm report, practice answers | 32 tests; four demo files checked in a browser |
| 2026-12-28 | Claude Code | "It should be a system where a patient is entered and goes from step to step, and the diabetes risk is calculated from blood pressure and other data"; "the UI must be beautiful but not overloaded". The student accepted the proposed logic and the mockup before the work | Risk protocol and model (`risk.py`, `risk_train.py`), patient cards, route, new web pages, tests | Protocol committed before training; the test part of NHANES used once; whole route checked in a browser |
| 2026-12-28 | Claude Code | "Adapt it to phones and tablets, add reading of analyses where there is just text on a photo". The student accepted the proposal: QR code, photo not stored, nothing sent to the cloud, a person checks the numbers | `access.py`, `reading.py`, `retina_check.py`, `tools/mac_reader.swift`, phone and tablet layout, documents version 1.2, new midterm report | 115 tests; reading measured on drawn photos only; reading of blood pressure monitors was removed after an experiment with wrong numbers; no real phone was used yet |

The student's own code walk-through is planned as PB-09 and is not done yet.

Exact prompts for the October sessions were not saved verbatim; the rows above summarise them from the commit history. From now on, key prompts are added here as they are used.

## Rules followed

- No AI-generated number is reported unless it was found on the cited primary page.
- Metrics are never written by AI from memory. They come from running the code on the dataset (since 26 December 2026, see `docs/results/`).
- No patient data was given to AI tools. The dataset was processed by local scripts that Claude Code started.
- One credential was shared: a Kaggle API token, used on 26 December 2026 only to download the dataset. It is not stored in the repository.
