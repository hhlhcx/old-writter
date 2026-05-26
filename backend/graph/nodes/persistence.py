from datetime import datetime, timezone
from backend.storage import project_store
from backend.storage.character_store import save_character_state
from backend.graph.state import NovelState
from typing import Callable


def make_persistence_node(get_character: Callable) -> Callable:
    def persistence_node(state: NovelState, writer=None) -> dict:
        project_id = state.get("project_id", "")
        current_chapter = state.get("current_chapter", 1)
        current_scene = state.get("current_scene", 1)
        revised_text = state.get("revised_text", state.get("narrator_text", ""))
        scene_title = state.get("scene_title", "")
        word_count = len(revised_text)

        if writer:
            writer({
                "event": "step",
                "data": {"step": 6, "total": 6, "agent": "Persistence", "status": "working"}
            })

        # Save chapter data
        chapter_data = project_store.get_chapter(project_id, current_chapter) or {
            "num": current_chapter,
            "title": f"第{current_chapter}章",
            "scenes": [],
        }

        scene_data = {
            "scene_num": current_scene,
            "title": scene_title,
            "text": revised_text,
            "word_count": word_count,
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }

        # Check for existing scene and replace or append
        existing = [s for s in chapter_data.get("scenes", []) if s["scene_num"] == current_scene]
        if existing:
            chapter_data["scenes"] = [
                scene_data if s["scene_num"] == current_scene else s
                for s in chapter_data["scenes"]
            ]
        else:
            chapter_data.setdefault("scenes", []).append(scene_data)

        chapter_data["content"] = "\n\n".join(s["text"] for s in chapter_data["scenes"])
        chapter_data["word_count"] = sum(s.get("word_count", 0) for s in chapter_data["scenes"])
        project_store.save_chapter(project_id, current_chapter, chapter_data)

        # Save character states (emotions already updated by reflect node)
        fragments = state.get("character_fragments", [])
        for frag in fragments:
            cid = frag.get("character_id", "")
            if not cid:
                continue
            character = get_character(cid) if callable(get_character) else get_character.get(cid, {})
            if character:
                # Add inner_thought to memory for supporting characters (main handled by reflect)
                if character.get("role") != "main" and "memory" not in character:
                    thought = frag.get("inner_thought", "")
                    if thought and "current_mood" in character:
                        pass  # supporting chars have no memory structure
                save_character_state(cid, character)

        # Update project progress
        project_store.update_project(
            project_id,
            current_chapter=current_chapter,
            current_scene=current_scene,
        )

        if writer:
            writer({
                "event": "content",
                "data": {"chapter": current_chapter, "scene": current_scene, "text": revised_text}
            })
            writer({
                "event": "complete",
                "data": {"chapter": current_chapter, "word_count": word_count}
            })

        return {"word_count": word_count}

    return persistence_node
