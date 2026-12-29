# Sprint plan

Version 1.2, 28 December 2026. One sprint is one course week. The dates of the midterm, PA3 and PA4 are from Moodle, the endterm is in week 10 of the syllabus.

| Sprint | Dates | Goal | Backlog | Estimate, hours | Milestone |
| --- | --- | --- | --- | --- | --- |
| 1 | 7–13 Dec | Topic, charter, related work | - | - | PA1 |
| 2 | 14–20 Dec | PA1 defence, preparation for PA2 | - | - | - |
| 3 | 21–27 Dec | Requirements, risks, architecture, proof of concept | PB-01, PB-02, PB-03, PB-04, PB-05, PB-06, PB-07, PB-08 | 44.5 | PA2, 27 Dec |
| 4 | 28 Dec–3 Jan | Demo, code walk-through, patient system | PB-09, PB-10, PB-11, PB-30, PB-31, PB-32, PB-33, PB-35, PB-37, PB-38, PB-39 | 64.0 | Midterm (MTR), 3 Jan |
| 5 | 4–10 Jan | Better preprocessing, reading test with a real phone | PB-29, PB-40 | 6.3 | - |
| 6 | 11–17 Jan | CI, first release | PB-15, PB-34 | 7.2 | PA3, 17 Jan |
| 7 | 18–24 Jan | Better retina model, security, IDRiD | PB-12, PB-18, PB-19 | 18.3 | - |
| 8 | 25–31 Jan | External test, pilot, evaluation report | PB-20, PB-21, PB-22 | 17.0 | PA4, 31 Jan |
| 9 | 1–7 Feb | Docker, missing checks, technical report | PB-16, PB-17, PB-25 | 16.5 | - |
| 10 | 8–14 Feb | Final package and rehearsal | PB-24, PB-26 | 12.5 | Endterm (ETR), week 10 |

## Load

Sprints 5 to 10 need 77.8 hours. The course gives about 15 hours per week, 90 hours for six weeks, so 12.2 hours are free. This time is kept for the code walk-through and for errors found with real photos. If a sprint is late, the parts are cut in this order: EyePACS pretraining in PB-12 (512 px and the loss stay), PB-17, contrast correction in PB-29.

## Changes from version 1.1

- PB-30 to PB-33 were planned for sprints 5 and 6 and are done in sprint 4. They are done before the supervisor approved the new scope.
- New and done: PB-37 (phones), PB-38 (lab sheets), PB-39 (retina check).
- New and open: PB-40, the reading test with real photos. PB-41, a reader for Docker, only if time remains.

## Changes from version 1.0

- New in 1.1: PB-30 to PB-36.
- PB-12 is bigger: a better retina model and not only class weights. It is now in sprint 7, because PA3 needs the patient screen first.
- Moved: Docker (PB-16) and small checks (PB-17) to sprint 9, the pilot (PB-20) to sprint 8, clean setup (PB-24) to sprint 10.
- Only if time remains: ResNet50 (PB-13), one report per run (PB-14), Messidor-2 (PB-23).

Hours in sprint 3 are estimates of manual work. AI tools wrote a large part of the first code, so the walk-through PB-09 is in sprint 4. The estimate of sprint 4 is also manual work: AI tools wrote the patient system, so this number is not my real time. Real hours are not recorded yet, so progress is measured by finished items and their estimates.
