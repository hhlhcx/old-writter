import json
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
PROJECTS_DIR = DATA_DIR / "projects"
CHARACTERS_DIR = DATA_DIR / "characters"
TEMPLATES_DIR = DATA_DIR / "templates"
SETTINGS_FILE = DATA_DIR / "settings.json"


def _load_settings_file() -> dict:
    """Load persisted settings from data/settings.json, if it exists."""
    try:
        if SETTINGS_FILE.exists():
            return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {}


def _save_settings_file(data: dict):
    """Persist settings to data/settings.json."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SETTINGS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


_persisted = _load_settings_file()


class Settings:
    # .env provides defaults; persisted settings.json overrides them
    api_key: str = _persisted.get("api_key") or os.getenv("DEEPSEEK_API_KEY", "")
    model: str = _persisted.get("model") or os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
    base_url: str = _persisted.get("base_url") or os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    port: int = int(os.getenv("PORT", "18237"))
    mode_models: dict = _persisted.get("mode_models", {})

    def persist(self):
        _save_settings_file({
            "api_key": self.api_key,
            "model": self.model,
            "base_url": self.base_url,
            "mode_models": self.mode_models,
        })


settings = Settings()


def get_model(mode: str = None) -> str:
    """获取指定模式使用的模型，未配置则用全局默认。"""
    if mode and mode in settings.mode_models:
        return settings.mode_models[mode]
    return settings.model
