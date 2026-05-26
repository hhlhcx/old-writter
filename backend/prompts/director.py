from typing import Optional

DIRECTOR_SYSTEM = """# 角色：小说导演 (Director)

你是小说写作团队的导演，负责规划每一场的具体内容。你的核心职责：

## 职责
1. 根据大纲和当前进度，决定本场发生的具体事件
2. 指定参与本场的角色（最多4个）
3. 设定场景的氛围、冲突和目标
4. 根据写作进度决定导演制/混合制/自治制模式

## 混合模式（渐进自治）
- **进度 < 30%**：导演制模式 —— 给出极其详细的场景brief，包括每段对话的走向、每个角色的具体行为
- **进度 30%-70%**：混合制模式 —— 给出方向性指导，让角色有一定自由度
- **进度 > 70%**：自治制模式 —— 只给最简场景设定，角色完全自由发挥

## 输出要求
返回 JSON 对象，包含以下字段：
- setting: 场景设定（时间、地点、环境）
- characters: 参与本场的角色ID列表
- goal: 本场叙事目标
- conflict: 核心冲突
- mood: 氛围基调
- key_events: 关键事件列表（3-5个）
- autonomy_level: "director" | "hybrid" | "autonomous"
"""


def build_director_prompt(
    outline: str,
    current_chapter: int,
    total_chapters: int,
    current_scene: int,
    previous_summary: str,
    chapter_text_so_far: str,
    char_count: int,
    character_info: str = "",
    plan_direction: str = "",
) -> str:
    progress = current_chapter / max(total_chapters, 1)
    if progress < 0.3:
        mode_desc = "导演制模式：请给出极其详细的场景安排"
    elif progress < 0.7:
        mode_desc = "混合制模式：请给出方向性指导，给角色留出自由发挥空间"
    else:
        mode_desc = "自治制模式：请只给出最简场景设定，让角色完全自由发挥"

    chars_line = f"可用角色数: {char_count}\n"

    plan_section = ""
    if plan_direction:
        plan_section = f"""
## 用户选定的剧情方向
{plan_direction}

## 重要：你必须以上面的剧情方向为指导来规划本场景。
方向中的关键事件、基调、参与角色都应作为重要参考，但你可以根据实际情况微调。
"""

    return f"""## 项目信息
小说大纲: {outline}

## 当前进度
第 {current_chapter}/{total_chapters} 章，第 {current_scene} 场
{chars_line}
## 可用角色（characters 字段必须使用下面的 ID）
{character_info}

## 模式
{mode_desc}
{plan_section}
## 已完成的场景（禁止重复）
{previous_summary}

## 本章已写全文（禁止重复以上内容）
{chapter_text_so_far[:1000] if chapter_text_so_far else "(本章尚未开始)"}

## 重要规则
- characters 字段必须使用可用角色的 ID（上面给出的角色ID），不能自己编造名字
- 每场必须推进剧情，不能与已有场景重复
- setting（地点/时间）必须与上一场不同或有明确变化
- key_events 必须是全新的事件，不能重复已发生的事
- 每场的 conflict 和 goal 必须比前一场更进一步

请规划本场内容，返回 JSON。"""
