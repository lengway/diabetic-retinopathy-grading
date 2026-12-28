"""Web service. Run: uvicorn dr_assistant.api:app --app-dir src"""
import logging
import os
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, File, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import patients
from .model import Grader
from .risk import RiskModel
from .storage import Storage
from .validation import MAX_BYTES, UploadError, decode_upload

STATIC = Path(__file__).parent / "static"
log = logging.getLogger("dr_assistant")
NOTICE = ("This result was produced by an AI model. Research prototype, not a medical device. It is not a diagnosis, "
          "and a negative flag does not exclude other diseases.")


def error(request: Request, status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message},
                         "request_id": request.state.request_id}, status_code=status)


def create_app(bundle_dir: Path | None = None, db_path: Path | None = None, risk_path: Path | None = None) -> FastAPI:
    app = FastAPI(title="DR Grading Assistant", version="0.3.0")
    app.state.storage = Storage(db_path or Path(os.environ.get("DR_DB", "data/app/patients.db")))
    app.state.grader = app.state.risk = None
    try:
        app.state.grader = Grader(bundle_dir or Path(os.environ.get("DR_BUNDLE", "runs/bundle")))
    except Exception as exc:
        log.error("Model bundle is not loaded: %s", type(exc).__name__)
    try:
        app.state.risk = RiskModel(risk_path or Path(os.environ.get("DR_RISK", "runs/risk/risk.json")))
    except Exception as exc:
        log.error("Risk model is not loaded: %s", type(exc).__name__)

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
        # Only technical fields are logged: no image, no file name. The path is a template, so there is no patient code.
        path = getattr(request.scope.get("route"), "path", "-")
        log.info("request_id=%s path=%s status=%s ms=%.0f", request.state.request_id, path,
                 response.status_code, (time.perf_counter() - start) * 1000)
        if path.startswith(patients.router.prefix):
            response.headers["Cache-Control"] = "no-store"  # patient data does not stay in the browser cache
        return response

    @app.exception_handler(UploadError)
    @app.exception_handler(patients.ApiError)
    async def known_error(request: Request, exc):
        return error(request, exc.status, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def wrong_input(request: Request, exc: RequestValidationError):
        fields = [str(e["loc"][-1]) for e in exc.errors()]
        if "image" in fields:
            return error(request, 422, "missing_image", "Send one file in the 'image' field.")
        # Only the names of the fields are returned, not the values.
        return error(request, 422, "wrong_input", "Check these fields: " + ", ".join(fields) + ".")

    @app.get("/")
    def page():
        return FileResponse(STATIC / "index.html")

    @app.get("/single")
    def single_page():
        """Check of one photo without a patient. Nothing is stored."""
        return FileResponse(STATIC / "single.html")

    @app.get("/health")
    def health():
        return {"status": "ok", "model_loaded": app.state.grader is not None,
                "risk_model_loaded": app.state.risk is not None}

    @app.post("/api/v1/predict")
    def predict(request: Request, image: UploadFile = File(...)):
        picture = decode_upload(image.file.read(MAX_BYTES + 1))
        if app.state.grader is None:
            return error(request, 503, "model_unavailable", "The model is not loaded.")
        return {"request_id": request.state.request_id, **app.state.grader.predict(picture), "notice": NOTICE}

    app.include_router(patients.router)
    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    # The service has no login, so it answers only to this computer. This also stops DNS rebinding from other sites.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])
    return app


app = create_app()
