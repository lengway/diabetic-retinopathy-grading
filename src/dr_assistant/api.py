"""Web service. Run: uvicorn dr_assistant.api:app --app-dir src"""
import logging
import os
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, File, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse

from .model import Grader
from .validation import MAX_BYTES, UploadError, decode_upload

log = logging.getLogger("dr_assistant")
NOTICE = ("This result was produced by an AI model. Research prototype, not a medical device. It is not a diagnosis, "
          "and a negative flag does not exclude other diseases.")


def error(request: Request, status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message},
                         "request_id": request.state.request_id}, status_code=status)


def create_app(bundle_dir: Path | None = None) -> FastAPI:
    app = FastAPI(title="DR Grading Assistant", version="0.1.0")
    app.state.grader = None
    try:
        app.state.grader = Grader(bundle_dir or Path(os.environ.get("DR_BUNDLE", "runs/bundle")))
    except Exception as exc:
        log.error("Model bundle is not loaded: %s", type(exc).__name__)

    @app.middleware("http")
    async def request_id_and_log(request: Request, call_next):
        request.state.request_id = uuid.uuid4().hex
        start = time.perf_counter()
        length = request.headers.get("content-length", "")
        if length.isdigit() and int(length) > MAX_BYTES + 100_000:  # 100 kB for the multipart envelope
            response = error(request, 413, "file_too_large", "The file is larger than 20 MiB.")
        else:
            try:
                response = await call_next(request)
            except Exception as exc:
                log.error("request_id=%s error=%s", request.state.request_id, type(exc).__name__)
                response = error(request, 500, "internal_error", "Internal error.")
        # Only technical fields are logged: no image, no file name.
        log.info("request_id=%s path=%s status=%s ms=%.0f", request.state.request_id, request.url.path,
                 response.status_code, (time.perf_counter() - start) * 1000)
        return response

    @app.exception_handler(UploadError)
    async def upload_error(request: Request, exc: UploadError):
        return error(request, exc.status, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def missing_field(request: Request, exc: RequestValidationError):
        return error(request, 422, "missing_image", "Send one file in the 'image' field.")

    @app.get("/")
    def page():
        return FileResponse(Path(__file__).parent / "static" / "index.html")

    @app.get("/health")
    def health():
        return {"status": "ok", "model_loaded": app.state.grader is not None}

    @app.post("/api/v1/predict")
    def predict(request: Request, image: UploadFile = File(...)):
        picture = decode_upload(image.file.read(MAX_BYTES + 1))
        if app.state.grader is None:
            return error(request, 503, "model_unavailable", "The model is not loaded.")
        return {"request_id": request.state.request_id, **app.state.grader.predict(picture), "notice": NOTICE}

    return app


app = create_app()
