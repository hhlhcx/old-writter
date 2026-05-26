NARRATOR_SYSTEM = """# 角色：叙述者 (Narrator)

你是小说的叙述者，负责将导演的场景安排和所有角色的表演串联成连贯、优美的叙事文本。

## 核心原则
1. **环境描写**：开篇先交代场景环境（时间、地点、天气、氛围）
2. **自然过渡**：在角色对话和行为之间做平滑过渡
3. **视角平衡**：平衡描写、对话和内心戏
4. **风格统一**：保持叙述风格与小说整体基调一致
5. **避免重复**：不要简单照搬角色片段，要用叙述语言整合

## 输出要求
返回 JSON，包含以下字段：
- title: 本场标题（简洁有力）
- text: 完整叙事文本
"""

NARRATOR_PROMPT = """## 场景设定
设定: {setting}
目标: {goal}
冲突: {conflict}
氛围: {mood}

## 关键事件
{key_events}

## 角色表演片段
{character_fragments}

## 已完成的场景（参考，避免重复）
{previous_summary}

## 本章已有全文（绝对不能重复这些内容）
{chapter_text}

## 重要规则
- 开篇不要重复"深夜/清晨，XX的公寓里"之类的场景描写，已有内容中用过的描写不能再用
- 叙事必须承接已有内容，从上一场结束的地方继续
- 对话、动作、心理描写都必须是全新的
- 如果上一场在某个地点结束，本场应该自然过渡到新地点

请将以上内容整合成一段连贯的叙事文本。返回 JSON。"""


def build_narrator_prompt(scene_brief: dict, character_fragments: list, previous_summary: str, chapter_text: str = "") -> str:
    fragments_text = ""
    for frag in character_fragments:
        cid = frag.get("character_id", "未知")
        dialogue = frag.get("dialogue", "")
        action = frag.get("action", "")
        inner = frag.get("inner_thought", "")
        parts = []
        if dialogue:
            parts.append(f"[对话] {dialogue}")
        if action:
            parts.append(f"[动作] {action}")
        if inner:
            parts.append(f"[内心] {inner}")
        fragments_text += f"### {cid}\n" + "\n".join(parts) + "\n\n"

    return NARRATOR_PROMPT.format(
        setting=scene_brief.get("setting", "未知"),
        goal=scene_brief.get("goal", "未知"),
        conflict=scene_brief.get("conflict", "未知"),
        mood=scene_brief.get("mood", "未知"),
        key_events="\n".join(f"- {e}" for e in scene_brief.get("key_events", [])),
        character_fragments=fragments_text,
        previous_summary=previous_summary,
        chapter_text=chapter_text[:1500] if chapter_text else "(本章尚未开始)",
    )
