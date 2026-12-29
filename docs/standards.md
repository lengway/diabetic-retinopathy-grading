# Standards and national requirements

Version 1.0, 26 December 2026 (PA2). This is a selected mapping, not an audit. Clause titles are from the public tables of contents of the standards, the full texts were not used.

| Clause | How it is used | Where |
| --- | --- | --- |
| 29148, 5.2.5 Characteristics of individual requirements | Each requirement has one ID, one statement and a criterion that can be checked | FR-02, FR-04, NFR-04 |
| 29148, 5.2.8 Requirements attributes | ID, priority, status and verification method for each row | All FR and NFR |
| 29148, 6.5.2 Requirements activities in verification | Requirement-to-test mapping | Section 1.5 |
| 29148, 9.6.7 Limitations; 9.6.8 Assumptions | Research use only, needs of users not confirmed yet | FR-07, section 1.1 |
| 29148, 9.6.11 External interfaces | API contract with codes and fields | FR-02, FR-09, NFR-03 |
| 29148, 9.6.14 Performance requirements | Response time with load and method | NFR-04 |
| 42010, 6.2 Stakeholders; 6.4 Concerns | Table of stakeholders and concerns | Section 3.1 |
| 42010, 6.6 Viewpoints; 6.7 Views | Context, container, component, sequence and data views | Figures 1–5 |
| 42010, 6.9 Correspondences | The same names in diagrams, code and requirements | Figures 2–4 |
| 42010, 6.10 Decisions and rationale | ADRs with alternatives and consequences | ADR-0001 to ADR-0007 |

## Kazakhstan

| Document | What it says | What it means here |
| --- | --- | --- |
| Law on Artificial Intelligence, No. 230-VIII of 17 Nov 2025, Art. 21 | Users must be told that a result or service is produced with AI | Applies as a design rule: FR-07, notice on the page and in the API |
| Same law, Art. 17 and 18 | The owner assigns a risk level and manages risks | Risk register is kept. A formal risk level is needed only before real use |
| Law on Personal Data, No. 94-V of 21 May 2013, Art. 17 | Personal data passed on for scientific research must be anonymised | Only public datasets without names are used. Patient cards have codes and invented patients. Photos of lab sheets are not stored: NFR-02 |
| Health Code, No. 360-VI of 7 July 2020, Art. 273 | Medical information about a person is confidential. Research use needs the consent of the patient | No clinic images are used. If the medical adviser offers images, consent comes first |
| Same code, Art. 23 | Medical devices need state registration | The prototype is not used for medical care and is not registered. Registration would be a separate project |

This list was prepared by the author. It is not confirmed with the supervisor yet.

Sources: [AI law](https://zakon.uchet.kz/rus/docs/Z2500000230), [personal data law](https://zakon.uchet.kz/rus/docs/Z1300000094), [health code](https://zakon.uchet.kz/rus/docs/K2000000360), [ISO/IEC/IEEE 29148:2018](https://www.iso.org/standard/72089.html), [ISO/IEC/IEEE 42010:2022](https://www.iso.org/standard/74393.html).
