"""SQLite storage (stdlib sqlite3) and lazy re-clustering."""
import sqlite3
import threading
from datetime import datetime, timezone
from typing import Iterable, List, Optional

from .models import MAX_T_MS
from .cluster import cluster_detections
from .ranking import sort_ranked

SCHEMA = """
CREATE TABLE IF NOT EXISTS detections (
  id TEXT PRIMARY KEY,
  drive_id TEXT NOT NULL,
  t_ms INTEGER NOT NULL,
  lat REAL NOT NULL,
  lon REAL NOT NULL,
  class TEXT NOT NULL,
  confidence REAL NOT NULL,
  received_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS detections_drive ON detections(drive_id);
CREATE TABLE IF NOT EXISTS potholes (
  id TEXT PRIMARY KEY,
  lat REAL NOT NULL,
  lon REAL NOT NULL,
  class TEXT NOT NULL,
  confidence REAL NOT NULL,
  confirmations INTEGER NOT NULL,
  first_seen TEXT NOT NULL,
  last_seen TEXT NOT NULL,
  rank REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS members (
  detection_id TEXT PRIMARY KEY,
  pothole_id TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS members_pothole ON members(pothole_id);
CREATE TABLE IF NOT EXISTS feedback (
  pothole_id TEXT PRIMARY KEY,
  kind TEXT,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Database:
    def __init__(self, path: str):
        self.conn = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.conn.row_factory = sqlite3.Row
        self.lock = threading.RLock()
        with self.lock:
            self.conn.execute("PRAGMA journal_mode=WAL")
            self.conn.executescript(SCHEMA)
            self.conn.execute("INSERT OR IGNORE INTO meta(key, value) VALUES ('dirty', '1')")
            self.conn.execute("INSERT OR IGNORE INTO meta(key, value) VALUES ('next_id', '1')")

    def close(self):
        with self.lock:
            self.conn.close()

    # ---- detections -------------------------------------------------------
    def insert_detections(self, dets: Iterable[dict]) -> tuple:
        accepted = duplicates = 0
        with self.lock:
            self.conn.execute("BEGIN")
            try:
                for d in dets:
                    cur = self.conn.execute(
                        "INSERT OR IGNORE INTO detections(id, drive_id, t_ms, lat, lon, class, confidence, received_at)"
                        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (d["id"], d["drive_id"], d["t_ms"], d["lat"], d["lon"], d["class"], d["confidence"], _now()),
                    )
                    if cur.rowcount:
                        accepted += 1
                    else:
                        duplicates += 1
                if accepted:
                    self.conn.execute("UPDATE meta SET value='1' WHERE key='dirty'")
                self.conn.execute("COMMIT")
            except Exception:
                self.conn.execute("ROLLBACK")
                raise
        return accepted, duplicates

    def stats(self) -> dict:
        self.ensure_clustered()
        with self.lock:
            c = self.conn
            det = c.execute("SELECT COUNT(*) FROM detections").fetchone()[0]
            drives = c.execute("SELECT COUNT(DISTINCT drive_id) FROM detections").fetchone()[0]
            pot = c.execute("SELECT COUNT(*) FROM potholes").fetchone()[0]
            last = c.execute("SELECT MAX(t_ms) FROM detections WHERE t_ms <= ?", (MAX_T_MS,)).fetchone()[0]
        last_iso = (
            datetime.fromtimestamp(last / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            if last is not None
            else None
        )
        return {"detections": det, "drives": drives, "potholes": pot, "last_detection_at": last_iso}

    # ---- clustering -------------------------------------------------------
    def ensure_clustered(self) -> None:
        """Re-cluster only when detections arrived since the last clustering."""
        with self.lock:
            if self.conn.execute("SELECT value FROM meta WHERE key='dirty'").fetchone()[0] != "1":
                return
            rows = [dict(r) for r in self.conn.execute("SELECT id, drive_id, t_ms, lat, lon, class, confidence FROM detections")]
            clusters = cluster_detections(rows)

            old_members = {}
            for r in self.conn.execute("SELECT detection_id, pothole_id FROM members"):
                old_members.setdefault(r["pothole_id"], set()).add(r["detection_id"])

            # Keep an id when the cluster still holds most of an old pothole's detections.
            # Greedy by overlap size, each old id used at most once.
            pairs = []
            for ci, cl in enumerate(clusters):
                ids = set(cl["member_ids"])
                for pid, old in old_members.items():
                    ov = len(ids & old)
                    if ov:
                        pairs.append((ov, ci, pid))
            pairs.sort(key=lambda x: (-x[0], x[1], x[2]))
            assigned, used = {}, set()
            for ov, ci, pid in pairs:
                if ci in assigned or pid in used:
                    continue
                assigned[ci] = pid
                used.add(pid)

            next_id = int(self.conn.execute("SELECT value FROM meta WHERE key='next_id'").fetchone()[0])
            self.conn.execute("BEGIN")
            try:
                self.conn.execute("DELETE FROM potholes")
                self.conn.execute("DELETE FROM members")
                for ci, cl in enumerate(clusters):
                    pid = assigned.get(ci)
                    if pid is None:
                        pid = f"p-{next_id}"
                        next_id += 1
                    cl["id"] = pid
                    self.conn.execute(
                        "INSERT INTO potholes(id, lat, lon, class, confidence, confirmations, first_seen, last_seen, rank)"
                        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (pid, cl["lat"], cl["lon"], cl["class"], cl["confidence"], cl["confirmations"],
                         cl["first_seen"], cl["last_seen"], cl["rank"]),
                    )
                    self.conn.executemany(
                        "INSERT INTO members(detection_id, pothole_id) VALUES (?, ?)",
                        [(m, pid) for m in cl["member_ids"]],
                    )
                self.conn.execute("UPDATE meta SET value=? WHERE key='next_id'", (str(next_id),))
                self.conn.execute("UPDATE meta SET value='0' WHERE key='dirty'")
                self.conn.execute("COMMIT")
            except Exception:
                self.conn.execute("ROLLBACK")
                raise

    # ---- potholes ---------------------------------------------------------
    def _row(self, r) -> dict:
        return {
            "id": r["id"],
            "lat": r["lat"],
            "lon": r["lon"],
            "class": r["class"],
            "confidence": round(r["confidence"], 4),
            "confirmations": r["confirmations"],
            "first_seen": r["first_seen"],
            "last_seen": r["last_seen"],
            "rank": round(r["rank"], 4),
            "feedback": r["feedback"],
        }

    _SELECT = (
        "SELECT p.*, f.kind AS feedback FROM potholes p LEFT JOIN feedback f ON f.pothole_id = p.id"
    )

    def list_potholes(
        self,
        cls: Optional[str] = None,
        min_confirmations: int = 1,
        bbox: Optional[tuple] = None,
        limit: int = 500,
    ) -> List[dict]:
        self.ensure_clustered()
        sql = self._SELECT + " WHERE p.confirmations >= ?"
        args: list = [min_confirmations]
        if cls:
            sql += " AND p.class = ?"
            args.append(cls)
        if bbox:
            min_lon, min_lat, max_lon, max_lat = bbox
            sql += " AND p.lon BETWEEN ? AND ? AND p.lat BETWEEN ? AND ?"
            args += [min_lon, max_lon, min_lat, max_lat]
        with self.lock:
            rows = [self._row(r) for r in self.conn.execute(sql, args)]
        return sort_ranked(rows)[:limit]

    def get_pothole(self, pid: str) -> Optional[dict]:
        self.ensure_clustered()
        with self.lock:
            r = self.conn.execute(self._SELECT + " WHERE p.id = ?", (pid,)).fetchone()
        return self._row(r) if r else None

    # ---- feedback ---------------------------------------------------------
    def set_feedback(self, pid: str, kind: Optional[str]) -> bool:
        self.ensure_clustered()
        with self.lock:
            if not self.conn.execute("SELECT 1 FROM potholes WHERE id = ?", (pid,)).fetchone():
                return False
            self.conn.execute(
                "INSERT INTO feedback(pothole_id, kind, updated_at) VALUES (?, ?, ?)"
                " ON CONFLICT(pothole_id) DO UPDATE SET kind=excluded.kind, updated_at=excluded.updated_at",
                (pid, kind, _now()),
            )
        return True
