import json

EXTRACTOR_SYSTEM = """# 角色提取器 (Character Extractor)

你是一个小说分析专家。你的任务是从给定的小说文本中识别所有角色，并提取他们的详细信息。

## 分析规则
1. **识别所有角色**：包括主角和配角，只要在文本中有实质性出场或被提及
2. **区分主角/配角**：戏份多、有内心描写的为主角(main)，戏份少、功能性出场的为配角(supporting)
3. **性格提取**：从对话、行为、内心描写中推断性格特征
4. **记忆提取**：从文本中提取该角色经历的关键事件，每个事件一句话
5. **关系提取**：角色之间的关系，用一句话描述

## 输出格式
返回 JSON 对象，包含：
```json
{
  "characters": [
    {
      "name": "角色名",
      "role": "main",
      "background": "角色背景简介（2-3句话）",
      "personality": {
        "traits": ["性格特征1", "特征2", "特征3"],
        "speaking_style": "说话风格描述",
        "values": ["价值观1", "价值观2"],
        "fears": ["恐惧1"]
      },
      "memory": {
        "long_term": ["关键事件1", "关键事件2"],
        "short_term": []
      },
      "relationships": {
        "其他角色名": {"feeling": "关系描述（一句话）"}
      },
      "goals": {
        "long_term": "长期目标",
        "short_term": "短期目标"
      }
    }
  ]
}
```

## 注意事项
- name 必须使用原文中的名字
- 如果文本中没有明确提到某人的价值观或恐惧，可以基于行为推断，但要合理
- memory.long_term 中的每条记忆应该是具体事件，不是抽象概括
- 如果只有配角，role 也应标为 "supporting"
- 每个 character 的 personality.traits 至少包含 2 个特征
- relationships 的 key 是另一个角色的 name
"""


def build_extraction_prompt(novel_text: str) -> str:
    return f"""## 小说文本

{novel_text}

## 任务
请分析上述文本，提取所有出场角色的详细信息。返回 JSON。"""


MERGE_SYSTEM = """# 角色合并专家

你有多份从同一部小说不同章节提取的角色数据。请将它们合并成一份完整、去重的角色列表。

## 合并规则

1. **按角色名去重**：同一个角色在不同章节中被提取多次，合并为一条
2. **personality.traits**：取并集去重，保留所有特征
3. **personality.speaking_style**：取更详细的描述
4. **personality.values / fears**：取并集去重
5. **memory.long_term**：合并去重，按逻辑顺序排列（先发生的事在前）
6. **relationships**：合并所有关系描述，同一关系取更详细的
7. **background**：合并为更完整的版本，保留所有关键信息
8. **goals**：取更具体的描述
9. **role**：如果某角色在多数章节被标为 main，则为 main；否则为 supporting

## 输出格式
返回 JSON：
```json
{
  "characters": [
    {
      "name": "角色名",
      "role": "main",
      "background": "合并后的完整背景",
      "personality": {
        "traits": ["合并后的特征"],
        "speaking_style": "说话风格",
        "values": ["价值观"],
        "fears": ["恐惧"]
      },
      "memory": {
        "long_term": ["按时间排序的关键事件"],
        "short_term": []
      },
      "relationships": {
        "其他角色名": {"feeling": "关系描述"}
      },
      "goals": {
        "long_term": "长期目标",
        "short_term": "短期目标"
      }
    }
  ]
}
```
"""


def build_merge_prompt(chunks_data: list[dict]) -> str:
    """chunks_data: [{index, title, characters: [...]}]"""
    parts = []
    for chunk in chunks_data:
        parts.append(f"""### 第{chunk['index']}章: {chunk.get('title', '')}
```json
{json.dumps({"characters": chunk["characters"]}, ensure_ascii=False, indent=2)}
```""")
    return "\n\n".join(parts) + "\n\n请合并以上所有章节的角色数据，返回去重后的完整角色列表 JSON。"
