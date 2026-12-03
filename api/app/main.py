"""RoadSense API. See docs/API_CONTRACT.md for the exact contract."""
import hmac
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.requests import Request

from .db import Database
from .models import (
    ClassName,
    DetectionBatch,
    DetectionResult,
    FeedbackIn,
    Ok,
    Pothole,
    PotholeList,
    Stats,
)

STATIC_DIR = Path(__file__).parent / "static"


def _bbox(value: Optional[str]) -> Optional[tuple]:
    if value is None:
        return None
    try:
        parts = [float(x) for x in value.split(",")]
        if len(parts) != 4 or parts[0] > parts[2] or parts[1] > parts[3]:
            raise ValueError
    except ValueError:
        raise HTTPException(422, "bbox must be min_lon,min_lat,max_lon,max_lat")
    return tuple(parts)


def _pothole(d: dict) -> Pothole:
    return Pothole(**{**d, "class_": d["class"]})


def create_app(db_path: Optional[str] = None, api_key: Optional[str] = None) -> FastAPI:
    path = db_path or os.environ.get("ROADSENSE_DB", "roadsense.db")
    key = api_key if api_key is not None else os.environ.get("ROADSENSE_API_KEY") or None

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        app.state.db = Database(path)
        yield
        app.state.db.close()

    app = FastAPI(title="RoadSense API", version="1.0.0", lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

    @app.exception_handler(RequestValidationError)
    def invalid(request: Request, exc: RequestValidationError):
        # Do not echo the input: a NaN in it cannot be written as JSON and would turn the 422 into a 500.
        errors = [{"loc": list(e.get("loc", ())), "msg": e.get("msg", "")} for e in exc.errors()[:20]]
        return JSONResponse(status_code=422, content={"detail": errors})

    def auth(x_api_key: Optional[str] = Header(default=None)):
        if key and not (x_api_key and hmac.compare_digest(x_api_key, key)):
            raise HTTPException(401, "missing or wrong API key")

    def db(request: Request) -> Database:
        return request.app.state.db

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/detections", response_model=DetectionResult, dependencies=[Depends(auth)])
    def post_detections(batch: DetectionBatch, d: Database = Depends(db)):
        accepted, dups = d.insert_detections(
            {**x.model_dump(), "class": x.class_} for x in batch.detections
        )
        return {"accepted": accepted, "duplicates": dups}

    @app.get(
        "/potholes",
        response_model=PotholeList,
        response_model_by_alias=True,
        dependencies=[Depends(auth)],
    )
    def get_potholes(
        cls: Optional[ClassName] = Query(default=None, alias="class"),
        min_confirmations: int = Query(default=1, ge=1),
        bbox: Optional[str] = None,
        limit: int = Query(default=500, ge=1, le=5000),
        d: Database = Depends(db),
    ):
        rows = d.list_potholes(cls, min_confirmations, _bbox(bbox), limit)
        return PotholeList(
            generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            potholes=[_pothole(r) for r in rows],
        )

    @app.get(
        "/potholes/{pothole_id}",
        response_model=Pothole,
        response_model_by_alias=True,
        dependencies=[Depends(auth)],
    )
    def get_pothole(pothole_id: str, d: Database = Depends(db)):
        row = d.get_pothole(pothole_id)
        if not row:
            raise HTTPException(404, "unknown pothole")
        return _pothole(row)

    @app.post("/feedback", response_model=Ok, dependencies=[Depends(auth)])
    def post_feedback(body: FeedbackIn, d: Database = Depends(db)):
        if not d.set_feedback(body.pothole_id, body.kind):
            raise HTTPException(404, "unknown pothole")
        return {"ok": True}

    @app.get("/stats", response_model=Stats, dependencies=[Depends(auth)])
    def get_stats(d: Database = Depends(db)):
        return d.stats()

    # Dashboard. The page itself is public; the data calls it makes carry the API key if one is set.
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="dashboard")
    return app


app = create_app()
