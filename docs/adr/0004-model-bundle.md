# ADR-0004: Model bundle with checksum, no database

Status: Accepted, 26 Dec 2026. The part about storage is replaced by ADR-0005

## Context

The grade depends on weights, preprocessing, temperature and threshold. If one of them is from another version, the answer is wrong and nobody sees it. Images are medical data and should not be stored.

## Options

| Option | For | Against |
| --- | --- | --- |
| Folder with weights.pt and bundle.json | Simple, all parts change together, checksum finds a wrong file | No history of requests |
| Values in the code or in environment variables | Very fast to write | Easy to mix versions |
| Database or model registry (MLflow) | History, comparison of runs | One more service, stored results need protection |

## Decision

One folder per model. The service checks SHA-256 and the preprocessing version at start and answers 503 if they do not match. Nothing about the user is stored.

## Consequences

Results cannot be found later by request_id, only the log line without the image. For this prototype it is acceptable.
