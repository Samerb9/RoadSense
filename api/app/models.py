"""Request and response models. Mirrors docs/API_CONTRACT.md exactly."""
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

# 1 January 2100 in ms: anything later is a broken clock or a bad client, and would break date formatting.
MAX_T_MS = 4102444800000

ClassName = Literal["pothole", "speed_bump", "manhole", "rough", "other"]
CLASSES = ("pothole", "speed_bump", "manhole", "rough", "other")
FeedbackKind = Literal["false_alarm", "fixed"]


class Detection(BaseModel):
    # Privacy rule: only these fields may arrive. Raw sensor traces are rejected with 422.
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    id: str = Field(min_length=1, max_length=200)
    drive_id: str = Field(min_length=1, max_length=200)
    t_ms: int = Field(ge=0, le=MAX_T_MS)
    lat: float = Field(ge=-90, le=90, allow_inf_nan=False)
    lon: float = Field(ge=-180, le=180, allow_inf_nan=False)
    class_: ClassName = Field(alias="class")
    confidence: float = Field(ge=0, le=1, allow_inf_nan=False)


class DetectionBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    detections: List[Detection] = Field(min_length=1, max_length=500)


class DetectionResult(BaseModel):
    accepted: int
    duplicates: int


class Pothole(BaseModel):
    id: str
    lat: float
    lon: float
    class_: ClassName = Field(serialization_alias="class")
    confidence: float
    confirmations: int
    first_seen: str
    last_seen: str
    rank: float
    feedback: Optional[FeedbackKind] = None


class PotholeList(BaseModel):
    generated_at: str
    potholes: List[Pothole]


class FeedbackIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pothole_id: str = Field(min_length=1, max_length=64)
    kind: Optional[FeedbackKind]


class Ok(BaseModel):
    ok: bool


class Stats(BaseModel):
    detections: int
    drives: int
    potholes: int
    last_detection_at: Optional[str]
