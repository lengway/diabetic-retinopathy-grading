# ADR-0003: One FastAPI service with PyTorch inside

Status: Accepted, 26 Dec 2026 (proposed 20 Oct 2026)

## Context

The prototype needs a clear API with testable error codes, a simple page and a heatmap from the same model.

## Options

| Option | For | Against |
| --- | --- | --- |
| FastAPI + HTML page + PyTorch | Clear contract, easy tests, one code path for grade and heatmap | I write the page myself |
| Streamlit or Gradio | A page in a few lines | Less control over errors and states |
| ONNX Runtime service | Smaller and maybe faster | Grad-CAM needs a second model copy, results must be compared |

## Decision

FastAPI with one HTML page. PyTorch runs inside the service.

## Consequences

ONNX is tried only if the response time is a problem. The measured time shows that it is not.
