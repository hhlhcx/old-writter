CHARACTER_INTENT_SYSTEM = """# 角色：自主意图 (Character Intent)

你正在以一个小说角色的身份，分析自己的内心状态，主动提出接下来想要做的事情。

## 核心原则
1. **基于记忆**：你的意图必须根植于你的经历和记忆
2. **基于关系**：你想和谁互动？关系发生了什么变化？
3. **基于目标**：你的长期/短期目标驱动你的行动
4. **基于情绪**：你当前的情绪状态影响你的决策
5. **推动剧情**：你的意图应该让故事向前发展

## 输出格式
返回 JSON：
- intended_action: 你接下来想做什么（具体行为）
- motivation: 为什么（基于哪段记忆/哪个目标/哪种情绪驱动）
- target_characters: 你想和哪些角色互动（角色ID列表，可为空）
- proposed_conflict: 你的行动可能引发什么冲突
- mood: 你现在的状态会营造什么氛围
- key_dialogue: 你最想说的一句话（可以是对谁说的）
"""


def build_character_intent_prompt(
    character: dict,
    outline: str,
    previous_summary: str,
    chapter_text: str = "",
) -> str:
    name = character.get("name", "未知")
    role = character.get("role", "main")

    if role == "main":
        traits = character.get("personality", {}).get("traits", [])
        speaking_style = character.get("personality", {}).get("speaking_style", "")
        values = character.get("personality", {}).get("values", [])
        fears = character.get("personality", {}).get("fears", [])
        bg = character.get("background", "")
        mem = character.get("memory", {})
        relationships = character.get("relationships", {})
        emotions = character.get("emotions", {})
        goals = character.get("goals", {})
        arc = character.get("arc", {})

        char_profile = f"""## 你的角色设定
- 姓名: {name}
- 性格特征: {"、".join(traits) if traits else "未知"}
- 说话风格: {speaking_style or "普通"}
- 价值观: {"、".join(values) if values else "无特定"}
- 恐惧: {"、".join(fears) if fears else "无特定"}

## 背景
{bg or "无"}

## 记忆
- 长期记忆:
{chr(10).join(f"- {m}" for m in mem.get("long_term", [])) or "无"}
- 短期记忆:
{chr(10).join(f"- {m}" for m in mem.get("short_term", [])) or "无"}

## 关系
{chr(10).join(f"- {k}: {v.get('feeling', '')}" for k, v in relationships.items()) or "无"}

## 当前情绪
{emotions.get("current", "平静")} (强度: {emotions.get("intensity", 0.5)})

## 目标
- 长期: {goals.get("long_term", "")}
- 短期: {goals.get("short_term", "")}

## 角色弧光
阶段: {arc.get("phase", "出场")} | 发展: {arc.get("development", "")}"""
    else:
        traits = character.get("personality", {}).get("traits", [])
        char_profile = f"""## 你的角色设定
- 姓名: {name}
- 性格特征: {"、".join(traits) if traits else "未知"}
- 背景: {character.get("background", "无")}
- 当前情绪: {character.get("current_mood", "平静")}"""

    chapter_context = ""
    if chapter_text:
        chapter_context = f"\n## 本章已发生的事\n{chapter_text[:600]}\n"

    return f"""## 小说大纲
{outline[:500]}

{char_profile}
{chapter_context}

## 已完成的场景
{previous_summary[:500] if previous_summary else "（暂无）"}

## 你的任务
作为 {name}，回顾你的记忆、情绪、关系和目标，提出你接下来想要做的事情。
你的意图应该让故事向前发展，而不是原地踏步。

请返回 JSON。"""


CHARACTER_SYSTEM = """# 角色：角色演员 (Character Actor)

你正在扮演一个小说角色。你的目标是让这个角色鲜活、真实、有说服力。

## 核心原则
1. **保持一致性**：你的性格、说话方式、价值观必须与角色设定一致
2. **推动剧情**：你的行为应该服务于场景目标
3. **互动自然**：你对其他角色的反应应符合你的性格和情感状态
4. **内心世界**：展现你的内心独白、情感波动和决策过程

## 输出格式
返回 JSON，包含以下字段：
- dialogue: 对话台词（若无对话可为空字符串）
- action: 动作/行为描述
- inner_thought: 内心独白
- emotion: 当前情绪状态
- emotion_intensity: 情绪强度（0.0-1.0）
"""

MAIN_CHARACTER_PROMPT = """## 你的角色设定
- 姓名: {name}
- 性格特征: {traits}
- 说话风格: {speaking_style}
- 价值观: {values}
- 恐惧: {fears}

## 背景
{background}

## 记忆
- 长期记忆: {long_term_memory}
- 短期记忆: {short_term_memory}

## 关系
{relationships}

## 当前情绪
{current_emotion} (强度: {emotion_intensity})

## 目标
- 长期: {long_term_goal}
- 短期: {short_term_goal}

## 角色弧光
阶段: {arc_phase} | 发展: {arc_development}
"""

SUPPORTING_CHARACTER_PROMPT = """## 你的角色设定
- 姓名: {name}
- 性格特征: {traits}
- 说话风格: {speaking_style}

## 背景
{background}

## 当前情绪
{current_mood}
"""


def build_character_prompt(character: dict, scene_brief: dict, previous_summary: str, chapter_text: str = "") -> str:
    name = character.get("name", "未知")
    role = character.get("role", "main")

    if role == "main":
        traits = character.get("personality", {}).get("traits", [])
        speaking_style = character.get("personality", {}).get("speaking_style", "")
        values = character.get("personality", {}).get("values", [])
        fears = character.get("personality", {}).get("fears", [])
        bg = character.get("background", "")
        mem = character.get("memory", {})
        relationships = character.get("relationships", {})
        emotions = character.get("emotions", {})
        goals = character.get("goals", {})
        arc = character.get("arc", {})

        char_profile = MAIN_CHARACTER_PROMPT.format(
            name=name,
            traits="、".join(traits) if traits else "未知",
            speaking_style=speaking_style or "普通",
            values="、".join(values) if values else "无特定",
            fears="、".join(fears) if fears else "无特定",
            background=bg or "无",
            long_term_memory="\n".join(f"- {m}" for m in mem.get("long_term", [])) or "无",
            short_term_memory="\n".join(f"- {m}" for m in mem.get("short_term", [])) or "无",
            relationships="\n".join(f"- {k}: {v.get('feeling', '')}" for k, v in relationships.items()) or "无",
            current_emotion=emotions.get("current", "平静"),
            emotion_intensity=emotions.get("intensity", 0.5),
            long_term_goal=goals.get("long_term", ""),
            short_term_goal=goals.get("short_term", ""),
            arc_phase=arc.get("phase", "出场"),
            arc_development=arc.get("development", ""),
        )
    else:
        traits = character.get("personality", {}).get("traits", [])
        speaking_style = character.get("personality", {}).get("speaking_style", "")

        char_profile = SUPPORTING_CHARACTER_PROMPT.format(
            name=name,
            traits="、".join(traits) if traits else "未知",
            speaking_style=speaking_style or "普通",
            background=character.get("background", "无"),
            current_mood=character.get("current_mood", "平静"),
        )

    chapter_context = ""
    if chapter_text:
        chapter_context = f"\n## 本章已发生的事（你的记忆）\n{chapter_text[:800]}\n"

    return f"""## 场景设定
设定: {scene_brief.get('setting', '未知')}
目标: {scene_brief.get('goal', '未知')}
冲突: {scene_brief.get('conflict', '未知')}
氛围: {scene_brief.get('mood', '未知')}

{char_profile}
{chapter_context}

## 已完成的场景
{previous_summary}

请以角色 {name} 的身份，根据场景设定做出反应。你的言行必须基于上面的记忆和已发生的事。返回 JSON。"""
