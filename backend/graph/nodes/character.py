import json
from backend.llm.client import llm_chat
from backend.prompts.character import CHARACTER_SYSTEM, CHARACTER_INTENT_SYSTEM, build_character_prompt, build_character_intent_prompt
from backend.graph.state import NovelState, CharacterInput
from typing import Callable


CHARACTER_REFLECT_SYSTEM = """# 角色反思

请回顾刚才的场景，以角色的身份反思：
1. 你对刚才发生的事情有什么感受？
2. 你对其他角色的看法有没有改变？
3. 你有什么新的想法或目标？
4. 这个场景中最重要的信息是什么？（需要记住的关键事实）

返回 JSON 格式：
- reflection: 反思内容（2-3句话）
- emotion_shift: 情绪变化描述
- relationship_changes: 关系变化（对象: 变化描述）
- key_memory: 本场景中最值得记住的关键信息（一句话）"""


def make_character_node(get_character: Callable) -> Callable:
    def character_node(input_data: CharacterInput, writer=None) -> dict:
        character_id = input_data.get("character_id", "")
        scene_brief = input_data.get("scene_brief", {})
        previous_summary = input_data.get("previous_scene_summary", "")
        chapter_text = input_data.get("chapter_text_so_far", "")

        character = get_character(character_id) if callable(get_character) else get_character.get(character_id, {})
        if not character:
            return {"character_fragments": [{
                "character_id": character_id,
                "dialogue": "",
                "action": f"{character_id} 不在场",
                "inner_thought": "",
                "emotion": "平静",
                "emotion_intensity": 0.5,
            }]}

        user_msg = build_character_prompt(character, scene_brief, previous_summary, chapter_text)
        result = llm_chat(CHARACTER_SYSTEM, user_msg, response_format={"type": "json_object"}, mode="character")
        fragment = json.loads(result)

        # Always overwrite character_id with the real one from Send input
        fragment["character_id"] = character_id

        return {"character_fragments": [fragment]}

    return character_node


def make_intent_node(get_character: Callable) -> Callable:
    def intent_node(input_data: dict, writer=None) -> dict:
        character_id = input_data.get("character_id", "")
        outline = input_data.get("outline", "")
        previous_summary = input_data.get("previous_scene_summary", "")
        chapter_text = input_data.get("chapter_text_so_far", "")

        character = get_character(character_id) if callable(get_character) else get_character.get(character_id, {})
        if not character:
            return {"character_intents": [{
                "character_id": character_id,
                "intended_action": "",
                "motivation": "角色不存在",
                "target_characters": [],
                "proposed_conflict": "",
                "mood": "平静",
            }]}

        user_msg = build_character_intent_prompt(character, outline, previous_summary, chapter_text)
        result = llm_chat(CHARACTER_INTENT_SYSTEM, user_msg, response_format={"type": "json_object"}, mode="intent")
        intent = json.loads(result)
        intent["character_id"] = character_id

        return {"character_intents": [intent]}

    return intent_node


def make_reflect_node(get_character: Callable, update_character: Callable) -> Callable:
    def reflect_node(state: NovelState, writer=None) -> dict:
        fragments = state.get("character_fragments", [])
        scene_text = state.get("revised_text", state.get("narrator_text", ""))
        scene_title = state.get("scene_title", "")

        for frag in fragments:
            cid = frag.get("character_id", "")
            character = get_character(cid) if callable(get_character) else get_character.get(cid, {})

            if not character:
                continue

            # Update emotion for ALL characters (main + supporting)
            if "emotions" in character and "emotion" in frag:
                character["emotions"]["current"] = frag.get("emotion", character["emotions"]["current"])
                character["emotions"]["intensity"] = frag.get("emotion_intensity", character["emotions"]["intensity"])
            if "current_mood" in character and "emotion" in frag:
                character["current_mood"] = frag.get("emotion", character["current_mood"])

            # Only main characters do deep reflection
            if character.get("role") != "main":
                if update_character:
                    update_character(cid, character)
                continue

            try:
                reflect_prompt = f"## 场景「{scene_title}」\n{scene_text[:1000]}\n\n## 你的角色\n{character.get('name', '')}\n\n回顾刚才的场景，记住关键信息。"
                result = llm_chat(CHARACTER_REFLECT_SYSTEM, reflect_prompt, response_format={"type": "json_object"}, mode="reflect")
                reflection = json.loads(result)

                if "memory" in character:
                    short_term = character["memory"].get("short_term", [])
                    short_term.insert(0, f"[{scene_title}] {reflection.get('reflection', '')[:150]}")
                    character["memory"]["short_term"] = short_term[:10]

                    if len(character["memory"]["short_term"]) >= 10:
                        long_term = character["memory"].get("long_term", [])
                        key = reflection.get("key_memory", "")
                        if key:
                            long_term.append(key)
                            character["memory"]["long_term"] = long_term[-20:]

                if "emotions" in character and "emotion_shift" in reflection:
                    character["emotions"]["current"] = reflection.get("emotion_shift", character["emotions"]["current"])

                rel_changes = reflection.get("relationship_changes", {})
                if rel_changes and isinstance(rel_changes, dict):
                    rels = character.get("relationships", {})
                    for target, change in rel_changes.items():
                        rels[target] = {"feeling": change}
                    character["relationships"] = rels

                if update_character:
                    update_character(cid, character)
            except Exception:
                if update_character:
                    update_character(cid, character)

        return {}

    return reflect_node
