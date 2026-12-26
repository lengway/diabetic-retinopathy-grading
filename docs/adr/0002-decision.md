# ADR-0002: EfficientNet-B0 as the first model

Status: Accepted for the baseline, 26 Dec 2026 (proposed 20 Oct 2026)

## Context

The first model must train on a laptop in hours, not days, and must be good enough to test the idea.

## Options

| Option | For | Against |
| --- | --- | --- |
| EfficientNet-B0 | About 4 million parameters, fast | Small lesions can disappear at 384 px |
| ResNet50 | Well known, easy to compare | About 6 times more parameters |
| RETFound | Pretrained on retinal images | Heavy, non-commercial licence, may have seen public test sets |

## Decision

EfficientNet-B0 first, ResNet50 on the same split as a comparison.

## Consequences

RETFound stays an option for the thesis. The choice is checked again when both models have test results.
