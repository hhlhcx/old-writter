# Writter 项目重构计划：基于 LangGraph 的多 Agent 小说写作系统

## Context

用户原本计划用 Claude Code team agent 方式开发 AI 小说写作工具，但 Windows 兼容性不佳。现决定改用 LangGraph（`C:\Users\hh\Desktop\work\text\langgraph-main`）的 StateGraph 架构作为后端编排框架。项目当前状态：**零代码**，仅有 3 份规划文档和空目录结构。

**关键决策**：
- `pip install langgraph` 作为依赖（不复制源码）
- LLM 调用直接用 `openai` SDK 对接 DeepSeek（不引入 langchain-openai）
- LangGraph 仅作图编排，不作 LLM 集成层
- 前端保持 Tauri 2.0 + 原生 JS/CSS

## 新目录结构

```
writter/
├── backend/
│   ├── server.py              # FastAPI + 14 个 API 端点 + SSE 流
│   ├── config.py              # 配置（API key、model、base_url、port）
│   ├── requirements.txt
│   ├── graph/
│   │   ├── __init__.py
│   │   ├── state.py           # NovelState TypedDict + CharacterInput
│   │   ├── builder.py         # build_novel_graph() -> CompiledStateGraph
│   │   └── nodes/
│   │       ├── __init__.py
│   │       ├── director.py    # director_node
│   │       ├── character.py   # make_character_node() 工厂
│   │       ├── narrator.py    # narrator_node
│   │       ├── editor.py      # editor_node
│   │       └── persistence.py # persistence_node
│   ├── llm/
│   │   ├── __init__.py
│   │   └── client.py          # get_llm_client(), llm_chat()
│   ├── prompts/
│   │   ├── __init__.py
│   │   ├── director.py        # Director 提示词模板
│   │   ├── character.py       # Character 提示词（主角/配角/反思）
│   │   ├── narrator.py        # Narrator 提示词
│   │   └── editor.py          # Editor 提示词
│   ├── models/
│   │   ├── __init__.py
│   │   └── data.py            # Pydantic 请求/响应模型
│   └── storage/
│       ├── __init__.py
│       ├── project_store.py   # 项目 CRUD
│       └── character_store.py # 角色 CRUD + CharacterManager
├── data/
│   ├── characters/            # 角色 JSON
│   └── projects/{id}/         # 项目数据 + output/
├── frontend/                  # Tauri 2.0（后续实现）
└── build.py
```

**与原方案的差异**：
- `core/pipeline.py` → `graph/builder.py`（LangGraph 定义流水线）
- `agents/base.py` 消除（每个节点函数独立）
- 新增 `prompts/` 集中管理提示词
- 新增 `llm/` 隔离 LLM 客户端

## 核心设计

### 1. NovelState — 共享状态

```python
class NovelState(TypedDict, total=False):
    # 输入
    project_id: str
    outline: str
    total_chapters: int
    current_chapter: int
    current_scene: int
    previous_scene_summary: str
    chapter_text_so_far: str
    # Director 输出
    scene_brief: dict
    # Character fan-out 输出（reducer: operator.add 追加）
    character_fragments: Annotated[list[dict], operator.add]
    # Narrator 输出
    narrator_text: str
    scene_title: str
    # Editor 输出
    revised_text: str
    issues: list[str]
    # 元数据
    word_count: int
```

关键：`character_fragments` 用 `Annotated[list, operator.add]`，多个 Send 并发的角色节点各自返回 `[one_fragment]`，自动合并为完整列表。

### 2. 图拓扑

```
[START] → director → {Send fan-out} → character_agent → narrator → editor → persistence → [END]
```

- `director` → 条件边 `fan_out_characters()` 返回 `list[Send]`
- `add_edge(["character_agent"], "narrator")` — 等待所有角色完成
- 每个角色节点通过 `Send` 并行执行，输入为 `CharacterInput`

### 3. 角色 Fan-out 机制

```python
def fan_out_characters(state: NovelState) -> list[Send]:
    return [Send("character_agent", {
        "scene_brief": state["scene_brief"],
        "character_id": cid,
        "previous_scene_summary": state.get("previous_scene_summary", ""),
        "character_fragments": [],
    }) for cid in state["scene_brief"]["characters"]]
```

### 4. SSE 流式桥接

`/generate` 端点用线程运行 LangGraph 同步 `stream(stream_mode="custom")`，通过 `StreamWriter` + `asyncio.Queue` 桥接到 FastAPI `StreamingResponse`。

### 5. 混合模式（渐进自治）

Director 节点根据 `current_chapter / total_chapters` 计算自治度：
- < 30%：导演制（详细 scene_brief + 严格指导）
- 30-70%：混合制（方向性指导 + 角色自由）
- \> 70%：自治制（最小 scene_brief，角色主导）

## 实现步骤

### Phase 1：基础层（先跑通 LLM + CRUD）

| Step | 文件 | 验收标准 |
|------|------|---------|
| 1 | `config.py`, `requirements.txt`, `llm/client.py` | `llm_chat()` 能调通 DeepSeek API |
| 2 | `models/data.py`, `storage/project_store.py`, `storage/character_store.py` | 项目和角色 CRUD 正常 |
| 3 | `server.py`（health + 12 个 CRUD 端点） | `uvicorn` 启动，`curl localhost:18237/health` 返回 `{"status":"ok"}` |

### Phase 2：图核心

| Step | 文件 | 验收标准 |
|------|------|---------|
| 4 | `graph/state.py` | TypedDict 定义正确 |
| 5 | `prompts/`（4 个模块） | 每个 builder 返回正确格式 |
| 6 | `graph/nodes/director.py` | 单独调用返回合法 scene_brief |
| 7 | `graph/nodes/character.py` | 单独调用返回 character_fragments |
| 8 | `graph/nodes/narrator.py`, `editor.py` | 各自独立运行正常 |
| 9 | `graph/nodes/persistence.py` | 写文件正确 |
| 10 | `graph/builder.py` | **端到端**：`graph.invoke()` 生成完整场景文本 |

### Phase 3：集成

| Step | 文件 | 验收标准 |
|------|------|---------|
| 11 | `server.py` `/generate` 端点 | SSE 流事件正确推送 |
| 12 | 前端（Tauri + 4 页面 + 3 组件） | UI 全流程可用 |

### Phase 4：打磨

| Step | 内容 |
|------|------|
| 13 | 端到端测试：3 主角 + 2 配角，生成 3 章 |
| 14 | 打包分发 |

## 依赖

```
fastapi>=0.115,<1.0
uvicorn[standard]>=0.30
openai>=1.60,<2.0
langgraph>=1.1,<1.3
typing-extensions>=4.15
pydantic>=2.0
python-dotenv>=1.0
```

## 风险

| 风险 | 应对 |
|------|------|
| langchain-protocol 版本兼容 | `typing-extensions>=4.15` 或 pin `langgraph<1.2.0` |
| Send fan-out 等待语义 | 先用 2 角色测试，确认 fragments 数量正确 |
| StreamWriter 参数名必须是 `writer` | 文档标注，代码检查 |
| DeepSeek JSON 模式兼容 | 只用 `json_object` 模式 + try/except 解析 |
| Token 超限 | 主角记忆做摘要压缩，配角用精简状态 |

## 验证方式

1. Phase 1 完成后：`curl localhost:18237/health` + 创建项目/角色 API 测试
2. Phase 2 完成后：Python 脚本直接 `graph.invoke()` 生成一个完整场景
3. Phase 3 完成后：`curl -N` SSE 测试 + Tauri UI 全流程
4. 最终：生成 3 章短篇小说，检查角色风格区分度和状态累积
