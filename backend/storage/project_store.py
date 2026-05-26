import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from backend.config import PROJECTS_DIR


def _project_dir(project_id: str) -> Path:
    return PROJECTS_DIR / project_id


def _meta_path(project_id: str) -> Path:
    return _project_dir(project_id) / "meta.json"


def _load(project_id: str) -> dict:
    p = _meta_path(project_id)
    if not p.exists():
        raise FileNotFoundError(f"Project {project_id} not found")
    data = json.loads(p.read_text(encoding="utf-8"))
    data.setdefault("character_groups", {})
    return data


def _save(project_id: str, data: dict):
    d = _project_dir(project_id)
    d.mkdir(parents=True, exist_ok=True)
    _meta_path(project_id).write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def create_project(name: str, outline: str, chapters: int) -> dict:
    pid = uuid.uuid4().hex[:12]
    data = {
        "id": pid,
        "name": name,
        "outline": outline,
        "chapters": chapters,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "current_chapter": 0,
        "current_scene": 0,
        "character_groups": {},
    }
    _save(pid, data)
    (_project_dir(pid) / "output").mkdir(exist_ok=True)
    return data


def list_projects() -> list[dict]:
    PROJECTS_DIR.mkdir(parents=True, exist_ok=True)
    results = []
    for d in sorted(PROJECTS_DIR.iterdir()):
        meta = d / "meta.json"
        if d.is_dir() and meta.exists():
            results.append(json.loads(meta.read_text(encoding="utf-8")))
    return results


def get_project(project_id: str) -> dict:
    return _load(project_id)


def update_project(project_id: str, **kwargs) -> dict:
    data = _load(project_id)
    for k, v in kwargs.items():
        if v is not None and k in data:
            data[k] = v
    _save(project_id, data)
    return data


def delete_project(project_id: str) -> bool:
    import shutil
    d = _project_dir(project_id)
    if not d.exists():
        return False
    shutil.rmtree(d)
    return True


def list_chapters(project_id: str) -> list[dict]:
    output_dir = _project_dir(project_id) / "output"
    if not output_dir.exists():
        return []
    chapters = []
    for f in sorted(output_dir.glob("chapter_*.json")):
        chapters.append(json.loads(f.read_text(encoding="utf-8")))
    return chapters


def get_chapter(project_id: str, num: int) -> dict | None:
    p = _project_dir(project_id) / "output" / f"chapter_{num:03d}.json"
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def save_chapter(project_id: str, num: int, data: dict):
    output_dir = _project_dir(project_id) / "output"
    output_dir.mkdir(parents=True, exist_ok=True)
    p = output_dir / f"chapter_{num:03d}.json"
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


# --- Character Groups ---

def list_character_groups(project_id: str) -> dict[str, list[str]]:
    data = _load(project_id)
    return data.get("character_groups", {})


def create_character_group(project_id: str, name: str, character_ids: list[str]) -> dict:
    data = _load(project_id)
    groups = data.setdefault("character_groups", {})
    if name in groups:
        raise ValueError(f"Group '{name}' already exists")
    groups[name] = character_ids
    _save(project_id, data)
    return groups


def update_character_group(project_id: str, name: str, new_name: str = None, character_ids: list[str] = None) -> dict:
    data = _load(project_id)
    groups = data.get("character_groups", {})
    if name not in groups:
        raise KeyError(f"Group '{name}' not found")
    if character_ids is not None:
        groups[name] = character_ids
    if new_name is not None and new_name != name:
        groups[new_name] = groups.pop(name)
    _save(project_id, data)
    return groups


def delete_character_group(project_id: str, name: str) -> bool:
    data = _load(project_id)
    groups = data.get("character_groups", {})
    if name not in groups:
        return False
    del groups[name]
    _save(project_id, data)
    return True
