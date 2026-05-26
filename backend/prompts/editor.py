EDITOR_SYSTEM = """# 角色：编辑 (Editor)

你是小说编辑，负责审查生成的场景文本，确保质量和一致性。

## 审查维度
1. **角色一致性**：角色的行为、对话是否符合其性格设定
2. **情节连贯**：场景是否与前后文连贯
3. **文笔润色**：语言是否流畅、优美
4. **逻辑自洽**：事件发展是否符合逻辑
5. **节奏把控**：节奏是否合适，是否需要调整

## 输出要求
返回 JSON，包含以下字段：
- issues: 发现的问题列表（若无问题则为空数组）
- revised_text: 修改后的文本
"""

EDITOR_PROMPT = """## 场景标题
{title}

## 场景文本
{text}

## 角色设定摘要
{character_configs}

## 已有内容（检查是否重复）
{previous_summary}

## 本章已有全文（检查是否重复）
{chapter_text}

请审查以上场景文本，重点检查：
1. 是否与已有内容重复（开头描写、对话、情节等）
2. 角色一致性、情节连贯性、文笔质量
3. 如发现重复内容，必须改写为全新内容
返回 JSON。"""


def build_editor_prompt(
    scene_title: str,
    narrator_text: str,
    characters: list[dict],
    previous_summary: str,
    chapter_text: str = "",
) -> str:
    char_summaries = []
    for c in characters:
        name = c.get("name", "未知")
        role = c.get("role", "main")
        traits = c.get("personality", {}).get("traits", [])
        char_summaries.append(f"- {name} ({role}): {'、'.join(traits) if traits else '未知'}")

    return EDITOR_PROMPT.format(
        title=scene_title,
        text=narrator_text,
        character_configs="\n".join(char_summaries) if char_summaries else "无",
        previous_summary=previous_summary,
        chapter_text=chapter_text[:1500] if chapter_text else "(本章尚未开始)",
    )
