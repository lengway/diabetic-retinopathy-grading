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

Exact prompts for the October sessions were not saved verbatim; the rows above summarise them from the commit history. From now on, key prompts are added here as they are used.

## Rules followed

- No AI-generated number is reported unless it was found on the cited primary page.
- No model, metric or experimental result in the project has been produced by AI; none has been measured yet.
- No credentials, patient data or dataset images were given to AI tools.
