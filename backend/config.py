import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
PROJECTS_DIR = DATA_DIR / "projects"
CHARACTERS_DIR = DATA_DIR / "characters"
TEMPLATES_DIR = DATA_DIR / "templates"

class Settings:
    api_key: str = os.getenv("DEEPSEEK_API_KEY", "")
    model: str = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
    base_url: str = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    port: int = int(os.getenv("PORT", "18237"))
    mode_models: dict = {}  # {"extraction": "deepseek-chat", "director": "deepseek-reasoner", ...}

settings = Settings()


def get_model(mode: str = None) -> str:
    """获取指定模式使用的模型，未配置则用全局默认。"""
    if mode and mode in settings.mode_models:
        return settings.mode_models[mode]
    return settings.model
