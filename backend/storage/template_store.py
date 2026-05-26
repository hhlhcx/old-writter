import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from backend.config import TEMPLATES_DIR


def _tmpl_path(tid: str) -> Path:
    return TEMPLATES_DIR / f"{tid}.json"


def _load(tid: str) -> dict:
    p = _tmpl_path(tid)
    if not p.exists():
        raise FileNotFoundError(f"Template {tid} not found")
    return json.loads(p.read_text(encoding="utf-8"))


def _save(tid: str, data: dict):
    TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
    _tmpl_path(tid).write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def create_template(name: str, source_preview: str, characters: list[dict], chapters: list[dict] = None) -> dict:
    tid = uuid.uuid4().hex[:12]
    now = datetime.now(timezone.utc).isoformat()
    data = {
        "id": tid,
        "name": name,
        "source_preview": source_preview[:200],
        "created_at": now,
        "characters": characters,
        "chapters": chapters or [],
    }
    _save(tid, data)
    return data


def list_templates() -> list[dict]:
    TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
    results = []
    for f in sorted(TEMPLATES_DIR.glob("*.json")):
        results.append(json.loads(f.read_text(encoding="utf-8")))
    return results


def get_template(tid: str) -> dict:
    return _load(tid)


def delete_template(tid: str) -> bool:
    p = _tmpl_path(tid)
    if not p.exists():
        return False
    p.unlink()
    return True
