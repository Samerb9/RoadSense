"""Ranking and confidence formulas (same as app/src/map/rank.ts)."""
import math
from typing import Iterable


def combined_confidence(confidences: Iterable[float]) -> float:
    """1 - prod(1 - c): independent drives agreeing raise the confidence."""
    p = 1.0
    for c in confidences:
        p *= 1.0 - c
    return 1.0 - p


def rank(confidence: float, confirmations: int) -> float:
    return confidence * math.log(1 + confirmations)


def sort_ranked(items: list) -> list:
    """Highest rank first, then most recently seen, then id for a stable order."""
    out = sorted(items, key=lambda x: x["id"])
    out.sort(key=lambda x: x["last_seen"], reverse=True)
    out.sort(key=lambda x: x["rank"], reverse=True)
    return out
