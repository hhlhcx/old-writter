from pydantic import BaseModel, Field
from typing import Optional


# --- Project ---

class ProjectCreate(BaseModel):
    name: str
    outline: str
    chapters: int = Field(default=3, ge=1, le=50)


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    outline: Optional[str] = None
    chapters: Optional[int] = None


class ProjectResponse(BaseModel):
    id: str
    name: str
    outline: str
    chapters: int
    created_at: str
    current_chapter: int = 0
    current_scene: int = 0


# --- Character ---

class MainCharConfig(BaseModel):
    traits: list[str] = []
    speaking_style: str = ""
    values: list[str] = []
    fears: list[str] = []


class SupportingCharConfig(BaseModel):
    traits: list[str] = []
    speaking_style: str = ""


class CharacterCreate(BaseModel):
    name: str
    role: str = Field(pattern="^(main|supporting)$")
    background: str = ""
    config: dict = {}


class CharacterUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = Field(default=None, pattern="^(main|supporting)$")
    background: Optional[str] = None
    config: Optional[dict] = None


class CharacterResponse(BaseModel):
    id: str
    name: str
    role: str
    background: str
    config: dict = {}
    created_at: str


class CharacterStateResponse(BaseModel):
    id: str
    name: str
    role: str
    personality: dict
    background: str
    memory: Optional[dict] = None
    relationships: Optional[dict] = None
    emotions: Optional[dict] = None
    goals: Optional[dict] = None
    secrets: Optional[list] = None
    arc: Optional[dict] = None
    current_mood: Optional[str] = None
    key_relationships: Optional[dict] = None


# --- Generate ---

class GenerateRequest(BaseModel):
    chapter_num: int = Field(ge=1)
    autonomy_mode: str = "director"  # "director" | "autonomous"
    character_ids: list[str] = []
    plan_direction: str = ""


# --- Character Groups ---

class CharacterGroupCreate(BaseModel):
    name: str
    character_ids: list[str]


class CharacterGroupUpdate(BaseModel):
    name: Optional[str] = None
    character_ids: Optional[list[str]] = None


# --- Plan ---

class PlanRequest(BaseModel):
    chapter_num: int = Field(ge=1)


# --- Chapter ---

class SceneInfo(BaseModel):
    scene_num: int
    title: str
    text: str


class ChapterResponse(BaseModel):
    num: int
    title: str
    scenes: list[SceneInfo] = []
    content: str = ""


class ChapterListItem(BaseModel):
    num: int
    title: str
    scenes: int
    word_count: int


# --- Settings ---

class SettingsUpdate(BaseModel):
    api_key: Optional[str] = None
    model: Optional[str] = None
    base_url: Optional[str] = None
    mode_models: Optional[dict] = None


class TestConnectionRequest(BaseModel):
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    model: Optional[str] = None


class ModelPreset(BaseModel):
    provider: str
    models: list[dict]


class SettingsResponse(BaseModel):
    api_key_set: bool
    model: str
    base_url: str
    model_presets: list[ModelPreset] = []
    mode_models: dict = {}
    available_models: list[dict] = []


# --- Templates ---

class TemplateExtractRequest(BaseModel):
    text: str


class TemplateCreateRequest(BaseModel):
    name: str
    characters: list[dict]
    chapters: list[dict] = []


class FromTemplateRequest(BaseModel):
    characters: list[dict]
    mode: str = "full"  # "personality" | "full"
