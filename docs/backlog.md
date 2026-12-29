# Product backlog

Version 1.2, 28 December 2026. Hours are three-point estimates of manual work: E = (O + 4M + P) / 6.

| ID | Item | Priority | Requirements | O | M | P | E, hours | Sprint | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PB-01 | Specification, risks, architecture, plan (PA2 documents) | Must | All | 8 | 10 | 14 | 10.3 | 3 | Done |
| PB-02 | Upload checks | Must | FR-01, FR-02, NFR-08 | 3 | 4 | 6 | 4.2 | 3 | Done |
| PB-03 | Preprocessing, duplicate search, data split | Must | NFR-05 | 4 | 6 | 10 | 6.3 | 3 | Done |
| PB-04 | CNN baseline training and test | Must | FR-03, NFR-06 | 4 | 6 | 12 | 6.7 | 3 | Done |
| PB-05 | Temperature scaling and threshold | Must | FR-04, FR-05 | 3 | 4 | 6 | 4.2 | 3 | Done |
| PB-06 | Grad-CAM on the original image | Should | FR-06 | 3 | 4 | 8 | 4.5 | 3 | Done |
| PB-07 | API contract, versions, error answers | Must | FR-09, NFR-03 | 3 | 4 | 6 | 4.2 | 3 | Done |
| PB-08 | Web page with four states | Must | FR-07, FR-08 | 3 | 4 | 6 | 4.2 | 3 | Done |
| PB-09 | Walk through all code and explain it without AI | Must | All | 4 | 6 | 8 | 6.0 | 4 | Open |
| PB-10 | Midterm demo script and progress report | Must | FR-01 to FR-09 | 4 | 6 | 8 | 6.0 | 4 | Done |
| PB-11 | Error analysis by grade, check of the black-border problem | Must | NFR-06, FR-06 | 2 | 3 | 5 | 3.2 | 4 | Done |
| PB-12 | Better model: pretraining on EyePACS, 512 px, loss for rare grades | Must | NFR-06 | 5 | 9 | 16 | 9.5 | 7 | Open |
| PB-29 | Better preprocessing: same round mask, contrast correction, train again | Must | NFR-06, FR-06 | 2 | 3 | 5 | 3.2 | 5 | Open |
| PB-13 | ResNet50 comparison on the same split | Should | NFR-06 | 2 | 3 | 6 | 3.3 | - | If time remains |
| PB-14 | One report per experiment run | Must | NFR-01 | 2 | 3 | 5 | 3.2 | - | If time remains |
| PB-15 | GitHub Actions: tests and linting | Must | NFR-01, NFR-03 | 2 | 4 | 6 | 4.0 | 6 | Open |
| PB-16 | Docker image | Must | NFR-01 | 3 | 5 | 8 | 5.2 | 9 | Open |
| PB-17 | Temporary folder test, keyboard check | Must | NFR-02, NFR-07 | 2 | 3 | 5 | 3.2 | 9 | Open |
| PB-18 | Security check: dependency scan, OWASP list | Must | NFR-08 | 3 | 5 | 8 | 5.2 | 7 | Open |
| PB-19 | Get IDRiD, check licence and labels | Must | NFR-05, NFR-06 | 2 | 3 | 8 | 3.7 | 7 | Open |
| PB-20 | Pilot review with a medical adviser | Should | FR-05, FR-06, FR-13 | 3 | 4 | 8 | 4.5 | 8 | Open |
| PB-21 | External test on IDRiD | Must | NFR-06 | 3 | 5 | 9 | 5.3 | 8 | Open |
| PB-22 | Testing and evaluation report (PA4) | Must | All | 5 | 7 | 10 | 7.2 | 8 | Open |
| PB-23 | External test on Messidor-2 | Should | NFR-06 | 3 | 4 | 9 | 4.7 | - | If time remains |
| PB-24 | Clean setup from README on another computer | Must | NFR-01 | 2 | 3 | 6 | 3.3 | 10 | Open |
| PB-25 | Technical report | Must | All | 5 | 8 | 12 | 8.2 | 9 | Open |
| PB-26 | Slides, demo rehearsal, final package (ETR) | Must | All | 6 | 9 | 13 | 9.2 | 10 | Open |
| PB-30 | Patient cards: local database, API, deletion | Must | FR-11, FR-12, FR-15, NFR-02 | 4 | 6 | 10 | 6.3 | 4 | Done |
| PB-31 | Patient screen: person diagram, both eyes, details by click | Must | FR-13, NFR-07 | 5 | 7 | 12 | 7.5 | 4 | Done |
| PB-32 | Diabetes risk model: NHANES data, protocol, training, test | Must | FR-14, NFR-09 | 4 | 7 | 12 | 7.3 | 4 | Done |
| PB-33 | Risk form and result on the patient screen | Must | FR-14, FR-17, FR-18 | 2 | 3 | 5 | 3.2 | 4 | Done |
| PB-34 | Release with a tag, code review and notes for PA3 | Must | All | 2 | 3 | 5 | 3.2 | 6 | Open |
| PB-35 | Agree the new scope with the supervisor, update SRS, risks and ADR | Must | All | 2 | 3 | 5 | 3.2 | 4 | In progress |
| PB-37 | Phone and tablet: layout, QR code, roles | Should | FR-20, NFR-10 | 4 | 7 | 12 | 7.3 | 4 | Done |
| PB-38 | Reading of printed lab sheets, test on drawn sheets | Should | FR-19 | 6 | 10 | 18 | 10.7 | 4 | Done |
| PB-39 | Check that a photo is a retina | Must | FR-21 | 2 | 3 | 6 | 3.3 | 4 | Done |
| PB-40 | Reading test on 30 printed sheets photographed with a phone | Must | FR-19, FR-20 | 2 | 3 | 5 | 3.2 | 5 | Open |
| PB-41 | Reader that works without macOS, for Docker | Could | FR-19 | 5 | 8 | 16 | 8.8 | - | If time remains |
| PB-36 | PDF report | Could | FR-16 | 3 | 4 | 7 | 4.3 | - | If time remains |
| PB-27 | Image quality check | Could | FR-10 | 6 | 10 | 20 | 11.0 | - | Not planned |
| PB-28 | Seeds 43 and 44, ordinal loss | Could | NFR-06 | 4 | 8 | 14 | 8.3 | - | If time remains |
