import json
from langgraph.types import Send
from backend.llm.client import llm_chat
from backend.prompts.director import DIRECTOR_SYSTEM, build_director_prompt
from backend.graph.state import NovelState


def director_node(state: NovelState, writer=None) -> dict:
    outline = state.get("outline", "")
    current_chapter = state.get("current_chapter", 1)
    total_chapters = state.get("total_chapters", 1)
    current_scene = state.get("current_scene", 1)
    previous_summary = state.get("previous_scene_summary", "")
    chapter_text_so_far = state.get("chapter_text_so_far", "")
    all_char_ids = state.get("scene_brief", {}).get("characters", [])
    char_count = len(all_char_ids)
    char_info = state.get("scene_brief", {}).get("character_info", "")
    plan_direction = state.get("plan_direction", "")

    if writer:
        writer({
            "event": "step",
            "data": {"step": 1, "total": 6, "agent": "Director", "status": "working"}
        })

    user_msg = build_director_prompt(
        outline=outline,
        current_chapter=current_chapter,
        total_chapters=total_chapters,
        current_scene=current_scene,
        previous_summary=previous_summary,
        chapter_text_so_far=chapter_text_so_far,
        char_count=char_count,
        character_info=char_info,
        plan_direction=plan_direction,
    )

    result = llm_chat(DIRECTOR_SYSTEM, user_msg, response_format={"type": "json_object"}, mode="director")
    scene_brief = json.loads(result)

    # Validate character IDs — if LLM returned junk, fallback to all characters
    chars = scene_brief.get("characters", [])
    valid = [c for c in chars if c in all_char_ids]
    if not valid:
        valid = all_char_ids[:4]
    scene_brief["characters"] = valid

    return {"scene_brief": scene_brief}


def fan_out_characters(state: NovelState) -> list[Send]:
    scene_brief = state.get("scene_brief", {})
    character_ids = scene_brief.get("characters", [])
    previous_summary = state.get("previous_scene_summary", "")
    chapter_text = state.get("chapter_text_so_far", "")

    sends = []
    for cid in character_ids:
        sends.append(Send(
            "character_agent",
            {
                "scene_brief": scene_brief,
                "character_id": cid,
                "previous_scene_summary": previous_summary,
                "chapter_text_so_far": chapter_text,
                "character_fragments": [],
            }
        ))
    return sends
