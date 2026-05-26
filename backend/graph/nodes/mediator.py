import json
from backend.llm.client import llm_chat
from backend.prompts.mediator import MEDIATOR_SYSTEM, build_mediator_prompt
from backend.graph.state import NovelState


def mediator_node(state: NovelState, writer=None) -> dict:
    character_intents = state.get("character_intents", [])
    outline = state.get("outline", "")
    current_chapter = state.get("current_chapter", 1)
    total_chapters = state.get("total_chapters", 1)
    current_scene = state.get("current_scene", 1)
    previous_summary = state.get("previous_scene_summary", "")
    chapter_text = state.get("chapter_text_so_far", "")
    all_char_ids = state.get("scene_brief", {}).get("characters", [])
    character_info = state.get("scene_brief", {}).get("character_info", "")

    if writer:
        writer({
            "event": "step",
            "data": {"step": 1, "total": 7, "agent": "Mediator", "status": "working"}
        })

    user_msg = build_mediator_prompt(
        character_intents=character_intents,
        outline=outline,
        current_chapter=current_chapter,
        total_chapters=total_chapters,
        current_scene=current_scene,
        previous_summary=previous_summary,
        chapter_text=chapter_text,
        character_info=character_info,
    )

    result = llm_chat(MEDIATOR_SYSTEM, user_msg, response_format={"type": "json_object"}, mode="mediator")
    scene_brief = json.loads(result)

    # Validate character IDs
    chars = scene_brief.get("characters", [])
    valid = [c for c in chars if c in all_char_ids]
    if not valid:
        valid = all_char_ids[:4]
    scene_brief["characters"] = valid

    # Preserve character_info for downstream fan-out
    scene_brief["character_info"] = character_info

    return {"scene_brief": scene_brief}
