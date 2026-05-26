import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from backend.config import CHARACTERS_DIR


def _char_path(char_id: str) -> Path:
    return CHARACTERS_DIR / f"{char_id}.json"


def _load(char_id: str) -> dict:
    p = _char_path(char_id)
    if not p.exists():
        raise FileNotFoundError(f"Character {char_id} not found")
    return json.loads(p.read_text(encoding="utf-8"))


def _save(char_id: str, data: dict):
    CHARACTERS_DIR.mkdir(parents=True, exist_ok=True)
    _char_path(char_id).write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def _build_main_state(cid: str, name: str, background: str, config: dict) -> dict:
    return {
        "id": cid,
        "name": name,
        "role": "main",
        "personality": {
            "traits": config.get("traits", []),
            "speaking_style": config.get("speaking_style", ""),
            "values": config.get("values", []),
            "fears": config.get("fears", []),
        },
        "background": background,
        "memory": {"long_term": [], "short_term": []},
        "relationships": {},
        "emotions": {"current": "平静", "intensity": 0.5},
        "goals": {
            "long_term": config.get("long_term_goal", ""),
            "short_term": config.get("short_term_goal", ""),
        },
        "secrets": [],
        "arc": {"phase": "出场", "development": ""},
    }


def _build_supporting_state(cid: str, name: str, background: str, config: dict) -> dict:
    return {
        "id": cid,
        "name": name,
        "role": "supporting",
        "personality": {
            "traits": config.get("traits", []),
            "speaking_style": config.get("speaking_style", ""),
        },
        "background": background,
        "current_mood": "平静",
        "key_relationships": {},
    }


def create_character(name: str, role: str, background: str, config: dict) -> dict:
    cid = uuid.uuid4().hex[:12]
    now = datetime.now(timezone.utc).isoformat()
    state = (
        _build_main_state(cid, name, background, config)
        if role == "main"
        else _build_supporting_state(cid, name, background, config)
    )
    state["created_at"] = now
    _save(cid, state)
    return state


def list_characters() -> list[dict]:
    CHARACTERS_DIR.mkdir(parents=True, exist_ok=True)
    results = []
    for f in sorted(CHARACTERS_DIR.glob("*.json")):
        results.append(json.loads(f.read_text(encoding="utf-8")))
    return results


def get_character(char_id: str) -> dict:
    return _load(char_id)


def update_character(char_id: str, **kwargs) -> dict:
    data = _load(char_id)
    for k, v in kwargs.items():
        if v is not None and k in ("name", "role", "background"):
            data[k] = v
    _save(char_id, data)
    return data


def delete_character(char_id: str) -> bool:
    p = _char_path(char_id)
    if not p.exists():
        return False
    p.unlink()
    return True


def save_character_state(char_id: str, state: dict):
    _save(char_id, state)


class CharacterManager:
    def __init__(self):
        self._characters: dict[str, dict] = {}

    def load_all(self):
        CHARACTERS_DIR.mkdir(parents=True, exist_ok=True)
        for f in CHARACTERS_DIR.glob("*.json"):
            data = json.loads(f.read_text(encoding="utf-8"))
            self._characters[data["id"]] = data

    def get(self, char_id: str) -> dict:
        return self._characters.get(char_id, {})

    def all_ids(self) -> list[str]:
        return list(self._characters.keys())

    def main_ids(self) -> list[str]:
        return [cid for cid, c in self._characters.items() if c.get("role") == "main"]

    def get_main_characters(self) -> list[dict]:
        return [c for c in self._characters.values() if c.get("role") == "main"]

    def get_supporting_characters(self) -> list[dict]:
        return [c for c in self._characters.values() if c.get("role") == "supporting"]

    def promote(self, char_id: str) -> dict:
        c = self._characters[char_id]
        if c["role"] == "main":
            return c
        new_state = _build_main_state(
            c["id"], c["name"], c.get("background", ""),
            {"traits": c.get("personality", {}).get("traits", []),
             "speaking_style": c.get("personality", {}).get("speaking_style", "")},
        )
        new_state["created_at"] = c.get("created_at", "")
        self._characters[char_id] = new_state
        _save(char_id, new_state)
        return new_state

    def update_state(self, char_id: str, state: dict):
        self._characters[char_id] = state
        _save(char_id, state)
