# Architecture

Version 1.0, 26 December 2026 (PA2). C4 model for the static structure, UML for the sequence and the data. Sources are in `diagrams/src/*.mmd`, exports in `diagrams/export/`. The October diagrams (context, use-case, components) are kept as history.

## Stakeholders and concerns

| Stakeholder | Concern | View |
|---|---|---|
| Primary-care doctor, operator | Simple upload, clear answer, clear errors | Context, sequence |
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
![Sequence](../diagrams/export/sequence-predict.png)

## Data
![Data](../diagrams/export/data-model.png)

There is no database. The manifest with labels stays on the author's computer, only image ids and the split are in Git. The bundle is described in [ADR-0004](adr/0004-model-bundle.md). Decisions: [ADR-0001](adr/0001-decision.md), [ADR-0002](adr/0002-decision.md), [ADR-0003](adr/0003-decision.md).
