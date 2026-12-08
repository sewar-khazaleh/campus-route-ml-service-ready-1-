"""Campus Route API.

Endpoints:
    GET  /health       liveness  -> is the process alive?
    GET  /ready        readiness -> is the model loaded and ready for traffic?
    GET  /departments  list of departments the model can route to
    POST /predict      route a student message to a department

Run locally:
    uvicorn app.main:app --reload
"""

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from app.config import Settings, get_settings
from app.departments import DEPARTMENTS, FALLBACK_DEPARTMENT
from app.model import ModelNotLoadedError, RouterModel
from app.schemas import HealthResponse, PredictRequest, PredictResponse

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("campus_route")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    model = RouterModel(settings.model_path, settings.confidence_threshold)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Load the model once at startup, not on every request.
        # If it fails we still start, so /health works and /ready reports 503
        # (Kubernetes then keeps the pod out of the Service until it is ready).
        try:
            model.load()
            logger.info("Model loaded: version=%s path=%s", model.version, settings.model_path)
        except ModelNotLoadedError as err:
            logger.error("Could not load model: %s", err)
        yield

    app = FastAPI(
        title="Campus Route",
        description="Routes student messages to the right university department.",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.model = model

    @app.get("/")
    def root():
        return {"service": "campus-route", "docs": "/docs"}

    @app.get("/health", response_model=HealthResponse)
    def health():
        return HealthResponse(status="ok", model_loaded=model.is_loaded, model_version=model.version)

    @app.get("/ready", response_model=HealthResponse)
    def ready():
        if not model.is_loaded:
            raise HTTPException(status_code=503, detail="Model not loaded")
        return HealthResponse(status="ready", model_loaded=True, model_version=model.version)

    @app.get("/departments")
    def departments():
        return {"departments": DEPARTMENTS, "fallback": FALLBACK_DEPARTMENT}

    @app.post("/predict", response_model=PredictResponse)
    def predict(body: PredictRequest):
        start = time.perf_counter()
        try:
            result = model.predict(body.text)
        except ModelNotLoadedError as err:
            raise HTTPException(status_code=503, detail="Model not loaded") from err

        latency_ms = (time.perf_counter() - start) * 1000
        # we log the decision but NOT the message text (it can contain personal info)
        logger.info(
            "predict department=%s confidence=%.3f needs_review=%s latency_ms=%.1f",
            result["department"],
            result["confidence"],
            result["needs_review"],
            latency_ms,
        )
        return result

    return app


app = create_app()
