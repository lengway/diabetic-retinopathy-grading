# ADR-0001: PyTorch as the ML framework

Status: Accepted, 26 Dec 2026 (proposed 20 Oct 2026)

## Context

Training runs on a Mac with Apple Silicon. Grad-CAM needs gradients. There is one developer.

## Options

| Option | For | Against |
| --- | --- | --- |
| PyTorch | Works on the Mac GPU (MPS), direct access to gradients, many pretrained models in timm | The service needs a large package |
| TensorFlow / Keras | Simple training API | More setup on the Mac, other pretrained models |
| JAX | Fast, clean gradients | More code of my own for training and serving |

## Decision

PyTorch with timm.

## Consequences

The proof of concept trained on MPS without changes in the code. Versions are fixed in requirements.txt. The price is a heavy Docker image in sprint 9.
