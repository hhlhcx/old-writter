from typing import Annotated, TypedDict, Optional

import operator


class SceneBrief(TypedDict, total=False):
    setting: str
    characters: list[str]
    goal: str
    conflict: str
    mood: str
    key_events: list[str]
    autonomy_level: str  # "director" | "hybrid" | "autonomous"


class CharacterInput(TypedDict):
    scene_brief: SceneBrief
    character_id: str
    previous_scene_summary: str
    chapter_text_so_far: str
    character_fragments: list
    outline: str


class NovelState(TypedDict, total=False):
    # Input
    project_id: str
    outline: str
    total_chapters: int
    current_chapter: int
    current_scene: int
    previous_scene_summary: str
    chapter_text_so_far: str

    # Director output
    scene_brief: SceneBrief

    # Character fan-out output (reducer: operator.add for Send aggregation)
    character_fragments: Annotated[list[dict], operator.add]

    # Narrator output
    narrator_text: str
    scene_title: str

    # Editor output
    revised_text: str
    issues: list[str]

    # Character intent (autonomous mode, reducer: operator.add for Send aggregation)
    character_intents: Annotated[list[dict], operator.add]

    # Metadata
    word_count: int
    autonomy_mode: str  # "director" | "autonomous"
    plan_direction: str
