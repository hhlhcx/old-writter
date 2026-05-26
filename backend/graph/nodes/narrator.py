import json
from backend.llm.client import llm_chat
from backend.prompts.narrator import NARRATOR_SYSTEM, build_narrator_prompt
from backend.graph.state import NovelState


def narrator_node(state: NovelState, writer=None) -> dict:
    scene_brief = state.get("scene_brief", {})
    character_fragments = state.get("character_fragments", [])
    previous_summary = state.get("previous_scene_summary", "")
    chapter_text = state.get("chapter_text_so_far", "")

    if writer:
        writer({
            "event": "step",
            "data": {"step": 3, "total": 6, "agent": "Narrator", "status": "working"}
        })

    user_msg = build_narrator_prompt(scene_brief, character_fragments, previous_summary, chapter_text)
    result = llm_chat(NARRATOR_SYSTEM, user_msg, response_format={"type": "json_object"}, mode="narrator")
    parsed = json.loads(result)

    return {
        "narrator_text": parsed.get("text", ""),
        "scene_title": parsed.get("title", "无标题"),
    }
