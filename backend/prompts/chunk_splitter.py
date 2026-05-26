PATTERN_DETECTOR_SYSTEM = """# 章节模式分析

你擅长分析小说文本的章节结构。请阅读下面的文本开头，判断：
1. 是否有明显的章节分隔？
2. 分隔方式是什么？（例如 "第X章"、"Chapter X"、空行、数字编号等）
3. 请给出一个 Python 正则表达式来匹配这些分隔

## 常见章节格式
- "第一章 标题" / "第1章" / "第1回" / "第1节"
- "Chapter 1" / "CHAPTER 1" / "Ch.1"
- 数字编号: "1" / "1." / "一、" / "一."
- 特殊标记: "###" / "***" / "---"
- 空行分隔（无明确章节标题）

## 输出格式
返回 JSON 对象：
{
  "has_chapters": true/false,
  "pattern_type": "numbered" | "named" | "marker" | "empty_line" | "none",
  "regex": "Python正则表达式（匹配章节分隔符，用 (?P<title>...) 捕获标题）",
  "description": "对分隔方式的简短描述",
  "example": "从文本中摘一个分隔的例子",
  "is_reliable": true/false
}

## 规则
- 如果文本有明确的章节标记，is_reliable 为 true
- 如果只是靠空行猜测，is_reliable 为 false
- regex 必须是合法的 Python re 表达式
- 如果分隔符同时包含章节号和标题，regex 用 (?P<title>...) 捕获完整标题
"""


def build_pattern_detection_prompt(text_start: str) -> str:
    return f"""请分析以下小说文本开头的章节结构，返回 JSON：

{text_start}"""
