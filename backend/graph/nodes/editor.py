import json
from backend.llm.client import llm_chat
from backend.prompts.editor import EDITOR_SYSTEM, build_editor_prompt
from backend.graph.state import NovelState


def editor_node(state: NovelState, writer=None) -> dict:
    scene_title = state.get("scene_title", "")
    narrator_text = state.get("narrator_text", "")
    previous_summary = state.get("previous_scene_summary", "")
    chapter_text = state.get("chapter_text_so_far", "")
    characters = state.get("character_fragments", [])

    if writer:
        writer({
            "event": "step",
            "data": {"step": 4, "total": 6, "agent": "Editor", "status": "working"}
        })

    user_msg = build_editor_prompt(scene_title, narrator_text, characters, previous_summary, chapter_text)
    result = llm_chat(EDITOR_SYSTEM, user_msg, response_format={"type": "json_object"}, mode="editor")
    parsed = json.loads(result)

    return {
        "revised_text": parsed.get("revised_text", narrator_text),
        "issues": parsed.get("issues", []),
    }
