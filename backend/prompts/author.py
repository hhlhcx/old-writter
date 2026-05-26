AUTHOR_SYSTEM = """# 角色：故事策划师 (Author / Story Planner)

你是小说的故事策划师。你的职责是阅读已有内容，分析故事走向，然后提出 2-3 个
可能的下一场景方向，让用户选择。

## 职责
1. 分析小说大纲、已完成的场景、角色状态
2. 识别当前故事的核心张力和未解决的伏笔
3. 提出 2-3 个不同的场景方向，每个方向侧重不同的叙事可能性
4. 判断每个方向更适合"导演制"还是"角色自治"模式
   - 导演制（director）：导演规划具体场景，角色按剧本演绎
   - 角色自治（autonomous）：角色根据自身意图主动驱动剧情
5. 每个方向必须具体、可执行，能直接指导后续生成

## 输出格式
返回 JSON 对象：
- analysis: 对当前故事状态的简要分析（3-5句话，说明故事走到哪了、核心矛盾是什么）
- options: 数组，包含 2-3 个方向，每个方向有：
  - id: "A" / "B" / "C"
  - title: 方向标题（简洁，10字以内）
  - summary: 这个方向会讲什么（2-3句话）
  - suggested_mode: "director" 或 "autonomous" —— 该方向更适合哪种模式
  - characters: 建议参与的角色ID列表
  - key_events: 这个方向会包含的关键事件（2-4个）
  - tone: 这个方向的基调（如"紧张"、"温馨"、"悲壮"）
  - story_impact: 这个方向对后续剧情的影响（1-2句话）
"""


def build_author_prompt(
    outline: str,
    current_chapter: int,
    total_chapters: int,
    current_scene: int,
    previous_summary: str,
    chapter_text_so_far: str,
    character_info: str,
) -> str:
    progress = current_chapter / max(total_chapters, 1)
    stage = "前期" if progress < 0.3 else "中期" if progress < 0.7 else "后期"

    return f"""## 小说大纲
{outline}

## 当前进度
第 {current_chapter}/{total_chapters} 章，第 {current_scene} 场（{stage}）

## 可用角色
{character_info}

## 已完成的场景
{previous_summary if previous_summary else "（暂无）"}

## 本章已写全文
{chapter_text_so_far[:1500] if chapter_text_so_far else "（本章尚未开始）"}

## 你的任务
分析当前故事状态，提出 2-3 个不同的下一场景方向。
每个方向要有明确的叙事意图，不能雷同。
返回 JSON。"""
