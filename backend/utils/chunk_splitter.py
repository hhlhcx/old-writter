import re
import json
from backend.llm.client import llm_chat
from backend.prompts.chunk_splitter import PATTERN_DETECTOR_SYSTEM, build_pattern_detection_prompt


def detect_chapter_pattern(text: str) -> dict:
    """用 LLM 分析小说开头的章节格式，返回切分规则。"""
    sample = text[:3000]
    user_msg = build_pattern_detection_prompt(sample)
    result = llm_chat(PATTERN_DETECTOR_SYSTEM, user_msg, response_format={"type": "json_object"}, mode="pattern_detection")
    return json.loads(result)


def split_into_chunks(text: str, pattern: dict) -> list[dict]:
    """根据 pattern 切分全文，返回 [{index, title, text}, ...]。"""
    if not pattern.get("has_chapters") or pattern.get("pattern_type") == "none":
        return _split_by_paragraphs(text)

    regex_str = pattern.get("regex", "")
    if not regex_str:
        return _split_by_paragraphs(text)

    try:
        regex = re.compile(regex_str, re.MULTILINE)
    except re.error:
        return _split_by_paragraphs(text)

    matches = list(regex.finditer(text))
    if not matches:
        return _split_by_paragraphs(text)

    chunks = []
    for i, m in enumerate(matches):
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        chunk_text = text[start:end].strip()
        if len(chunk_text) < 20:
            continue
        title = m.group("title") if "title" in (m.groupdict() or {}) else m.group(0).strip()
        chunks.append({
            "index": len(chunks) + 1,
            "title": title,
            "text": chunk_text,
        })

    # 如果第一章之前有前言/序言，也加入
    if matches and matches[0].start() > 50:
        preface = text[:matches[0].start()].strip()
        if len(preface) > 20:
            chunks.insert(0, {"index": 0, "title": "前言", "text": preface})
            for c in chunks:
                if c["index"] > 0:
                    c["index"] += 1

    if len(chunks) < 2:
        return _split_by_paragraphs(text)

    return chunks


def _split_by_paragraphs(text: str, max_chars: int = 5000) -> list[dict]:
    """无章节标记时，按段落边界切分，每块不超过 max_chars 字。"""
    paragraphs = re.split(r'\n\s*\n', text)
    chunks = []
    current = ""
    idx = 1

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        if len(current) + len(para) + 2 > max_chars and current:
            chunks.append({"index": idx, "title": f"段落 {idx}", "text": current.strip()})
            idx += 1
            current = ""
        current += para + "\n\n"

    if current.strip():
        chunks.append({"index": idx, "title": f"段落 {idx}", "text": current.strip()})

    if not chunks:
        chunks.append({"index": 1, "title": "全文", "text": text})

    return chunks
