"""Content Lock Engine (Hard Integrity Guard for Approved Event Briefs).

Locks critical approved fields (event name, date, time, venue, tagline, sponsors)
with SHA-256 field hashes. Any unauthorized drift blocks production export with
Exit Code 2 until either reverted or explicitly re-locked via `eda lock reset`.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

import kv_engine


def _norm(val) -> str:
    if isinstance(val, (dict, list)):
        return json.dumps(val, ensure_ascii=False, sort_keys=True)
    return " ".join(str(val or "").split()).strip()


def snapshot_locked_fields(event: dict) -> dict[str, str]:
    ev = event.get("event") or {}
    fields = {
        "event.name": _norm(ev.get("name")),
        "event.tagline": _norm(ev.get("tagline")),
        "event.date": _norm(ev.get("date")),
        "event.time": _norm(ev.get("time")),
        "event.venue": _norm(ev.get("venue")),
        "sponsors": _norm(event.get("sponsors") or []),
    }
    return {k: hashlib.sha256(v.encode("utf-8")).hexdigest()[:16] for k, v in fields.items()}


def lock_project(project_dir: Path, note: str = "Chốt nội dung Brief") -> dict:
    cfg_path = project_dir / "event.json"
    with kv_engine.project_lock(project_dir):
        event = json.loads(cfg_path.read_text(encoding="utf-8"))
        cur = event.get("content_lock") or {"locked": False, "history": []}
        hashes = snapshot_locked_fields(event)
        history = list(cur.get("history") or [])
        history.append({"action": "LOCK", "note": note, "at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
        event["content_lock"] = {
            "locked": True,
            "note": note,
            "locked_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "field_hashes": hashes,
            "history": history,
        }
        kv_engine.atomic_write_json(cfg_path, event)
        return event["content_lock"]


def check_lock(event: dict) -> tuple[bool, list[str]]:
    lk = event.get("content_lock") or {}
    if not lk.get("locked"):
        return True, []
    ref = lk.get("field_hashes") or {}
    now = snapshot_locked_fields(event)
    diffs = [k for k, hv in ref.items() if now.get(k) != hv]
    return len(diffs) == 0, diffs


def enforce_lock(event: dict) -> None:
    ok, diffs = check_lock(event)
    if not ok:
        raise PermissionError(
            "[CONTENT LOCK CHẶN] Nội dung đã khóa bị thay đổi trái phép tại: "
            + ", ".join(diffs)
            + ".\n  -> Hoàn tác chữ đúng Brief, hoặc chạy `eda lock reset <project_dir> --note \"<lý do khách đổi>\"` để chốt mốc mới."
        )
