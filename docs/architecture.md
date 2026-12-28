# Architecture

Version 1.2, 28 December 2026. C4 model for the static structure, UML for the sequence and the data. Sources are in `diagrams/src/*.mmd`, exports in `diagrams/export/`. The October diagrams (context, use-case, components) are kept as history.

## Stakeholders and concerns

| Stakeholder | Concern | View |
|---|---|---|
| Primary-care doctor, nurse, laboratory, photo room | Clear next step, work from a phone, clear errors | Context, sequence |
| Ophthalmologist | Exact grade, where the model looked | Context, component |
| Supervisor, committee | Can the result be repeated and checked | Container, data |
| Author | Easy to change the model without breaking the service | Container, component |

## Context
![Context](../diagrams/export/c4-context.png)

## Containers
![Containers](../diagrams/export/c4-container.png)

## Components
![Components](../diagrams/export/c4-component.png)

Preprocessing and metrics are shared by training and the service, so the service cannot prepare an image in another way than training did.

## Request
Check of one photo:

![Sequence](../diagrams/export/sequence-predict.png)

Reading of a lab sheet:

![Lab sheet](../diagrams/export/sequence-lab-sheet.png)

## Data
![Data](../diagrams/export/data-model.png)

Patient cards are in one local SQLite file, [ADR-0005](adr/0005-decision.md). The check of one photo stores nothing. The manifest with labels stays on the author's computer, only image ids and the split are in Git.

## Files of the service

| File | What it does |
|---|---|
| api.py | Pages, errors, log, check of one photo |
| access.py | QR codes, sessions of phones, check of the address |
| patients.py | Requests for patients |
| route.py | Rules: which step is next. No database inside, so it is easy to test |
| storage.py | SQLite |
| risk.py | Diabetes risk from the measurements |
| reading.py, tools/mac_reader.swift | Numbers from a lab sheet |
| retina_check.py | Is this picture a retina |
| validation.py, preprocessing.py, model.py, metrics.py | Check of the file and the grade of one eye |

## Decisions

- [ADR-0001](adr/0001-decision.md): PyTorch as the ML framework
- [ADR-0002](adr/0002-decision.md): EfficientNet-B0 as the first model
- [ADR-0003](adr/0003-decision.md): One FastAPI service with PyTorch inside
- [ADR-0004](adr/0004-model-bundle.md): Model bundle with checksum, no database
- [ADR-0005](adr/0005-decision.md): SQLite for patient cards
- [ADR-0006](adr/0006-decision.md): Offline reading of lab sheets with Apple Vision
- [ADR-0007](adr/0007-decision.md): One-time QR code instead of accounts
