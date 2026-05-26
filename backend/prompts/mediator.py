MEDIATOR_SYSTEM = """# 角色：场景协调者 (Mediator)

你是一个小说场景协调者。你收到了多个角色各自的意图和愿望，你的任务是将这些意图编织成一个连贯、有张力的场景。

## 职责
1. 分析每个角色的意图，找到意图之间的交汇点和冲突
2. 设定一个能容纳这些意图的场景环境
3. 确定本场的叙事目标和核心冲突
4. 让角色的意图碰撞产生戏剧性

## 原则
- **尊重角色意图**：场景必须回应角色的愿望，不能无视它们
- **制造碰撞**：当角色意图矛盾时，让它们正面碰撞
- **推进剧情**：场景必须让故事向前发展
- **自然合理**：场景设定要符合故事逻辑

## 输出格式
返回 JSON 对象，包含：
- setting: 场景设定（时间、地点、环境）
- characters: 参与本场的角色ID列表（必须使用提供的角色ID）
- goal: 本场叙事目标
- conflict: 核心冲突（最好来自角色意图的碰撞）
- mood: 氛围基调
- key_events: 关键事件列表（3-5个）
- intent_synthesis: 如何整合各角色意图的简要说明
"""


def build_mediator_prompt(
    character_intents: list[dict],
    outline: str,
    current_chapter: int,
    total_chapters: int,
    current_scene: int,
    previous_summary: str,
    chapter_text: str = "",
    character_info: str = "",
) -> str:
    intents_text_parts = []
    for intent in character_intents:
        cid = intent.get("character_id", "未知")
        action = intent.get("intended_action", "")
        motivation = intent.get("motivation", "")
        targets = intent.get("target_characters", [])
        conflict = intent.get("proposed_conflict", "")
        mood = intent.get("mood", "")
        dialogue = intent.get("key_dialogue", "")

        part = f"""### {cid}
- 想做什么: {action}
- 动机: {motivation}
- 想互动的角色: {", ".join(targets) if targets else "无特定"}
- 可能的冲突: {conflict}
- 氛围: {mood}
- 想说的话: {dialogue}"""
        intents_text_parts.append(part)

    intents_text = "\n\n".join(intents_text_parts) if intents_text_parts else "（无角色意图）"

    return f"""## 小说大纲
{outline[:500]}

## 当前进度
第 {current_chapter}/{total_chapters} 章，第 {current_scene} 场

## 可用角色（characters 字段必须使用下面的 ID）
{character_info}

## 角色意图
以下是各角色主动提出的意图：

{intents_text}

## 已完成的场景（禁止重复）
{previous_summary[:500] if previous_summary else "（暂无）"}

## 本章已写全文（禁止重复）
{chapter_text[:1000] if chapter_text else "(本章尚未开始)"}

## 你的任务
将上面的角色意图编织成一个连贯的场景。找到意图之间的交汇点和碰撞，设定合适的环境，让故事向前推进。

## 重要规则
- characters 字段必须使用可用角色的 ID，不能自己编造
- 场景必须回应角色的意图，不能无视它们
- 每场必须推进剧情，不能与已有场景重复
- setting 必须与上一场不同或有明确变化
- key_events 必须是全新的事件

请规划本场内容，返回 JSON。"""
