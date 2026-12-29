# ADR-0006: Offline reading of lab sheets with Apple Vision

Status: Accepted, 28 Dec 2026

## Context

Results from the laboratory come on paper or as a PDF. The sheet has a name and a national ID number. The text is in Russian and English. A wrong HbA1c can send the patient to a wrong step.

## Options

| Option | For | Against |
| --- | --- | --- |
| Apple Vision in a small Swift program | Offline, no extra model, reads Russian, the page can be made flat | Only macOS, no Kazakh |
| Tesseract or EasyOCR | Works on Linux and in Docker | One more large package, must be tested on photos |
| Vision model in the cloud | Can read almost any sheet | A name and an ID number leave the computer. It can also invent a number |

## Decision

Apple Vision. The program only returns text with positions. My Python rules look for nine known tests. A number is shown only if three readings agree and the value is possible. A person checks it. The photo is not stored.

## Consequences

Docker will not have this function (risk R21). Many blurred photos are refused. The displays of blood pressure monitors are not read: on 40 drawn displays a loose rule gave 9 wrong pairs, and a strict rule read only 7. The pressure is typed by hand.
