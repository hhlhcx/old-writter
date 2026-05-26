import asyncio
import json
import os
from threading import Thread
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware

from openai import OpenAI

from backend.models.data import (
    ProjectCreate, ProjectUpdate, ProjectResponse,
    CharacterCreate, CharacterUpdate, CharacterResponse, CharacterStateResponse,
    GenerateRequest, ChapterResponse, ChapterListItem,
    SettingsUpdate, SettingsResponse, TestConnectionRequest,
    TemplateExtractRequest, TemplateCreateRequest, FromTemplateRequest,
    CharacterGroupCreate, CharacterGroupUpdate, PlanRequest,
)
from backend.storage import project_store, character_store, template_store
from backend.config import settings
from backend.graph.builder import build_novel_graph

app = FastAPI(title="Writter - AI Novel Writer")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Health ---

@app.get("/health")
def health():
    return {"status": "ok"}


# --- Projects ---

@app.post("/projects", response_model=ProjectResponse)
def create_project(body: ProjectCreate):
    data = project_store.create_project(body.name, body.outline, body.chapters)
    return data


@app.get("/projects", response_model=list[ProjectResponse])
def list_projects():
    return project_store.list_projects()


@app.get("/projects/{pid}", response_model=ProjectResponse)
def get_project(pid: str):
    try:
        return project_store.get_project(pid)
    except FileNotFoundError:
        raise HTTPException(404, "Project not found")


@app.put("/projects/{pid}", response_model=ProjectResponse)
def update_project(pid: str, body: ProjectUpdate):
    try:
        return project_store.update_project(
            pid, name=body.name, outline=body.outline, chapters=body.chapters
        )
    except FileNotFoundError:
        raise HTTPException(404, "Project not found")


@app.delete("/projects/{pid}")
def delete_project(pid: str):
    if not project_store.delete_project(pid):
        raise HTTPException(404, "Project not found")
    return {"deleted": True}


# --- Characters ---

@app.post("/projects/{pid}/characters")
def add_character(pid: str, body: CharacterCreate):
    try:
        project_store.get_project(pid)
    except FileNotFoundError:
        raise HTTPException(404, "Project not found")
    state = character_store.create_character(
        body.name, body.role, body.background, body.config
    )
    return state


@app.get("/projects/{pid}/characters")
def list_characters(pid: str):
    try:
        project_store.get_project(pid)
    except FileNotFoundError:
        raise HTTPException(404, "Project not found")
    return character_store.list_characters()


@app.get("/projects/{pid}/characters/{cid}", response_model=CharacterStateResponse)
def get_character_state(pid: str, cid: str):
    try:
        project_store.get_project(pid)
    except FileNotFoundError:
        raise HTTPException(404, "Project not found")
    try:
        return character_store.get_character(cid)
    except FileNotFoundError:
        raise HTTPException(404, "Character not found")


@app.put("/projects/{pid}/characters/{cid}", response_model=CharacterResponse)
def update_character(pid: str, cid: str, body: CharacterUpdate):
    try:
        project_store.get_project(pid)
    except FileNotFoundError:
        raise HTTPException(404, "Project not found")
    try:
        return character_store.update_character(
            cid, name=body.name, role=body.role, background=body.background
        )
    except FileNotFoundError:
        raise HTTPException(404, "Character not found")


@app.delete("/projects/{pid}/characters/{cid}")
def delete_character(pid: str, cid: str):
    try:
        project_store.get_project(pid)
    except FileNotFoundError:
        raise HTTPException(404, "Project not found")
    if not character_store.delete_character(cid):
        raise HTTPException(404, "Character not found")
    return {"deleted": True}


@app.post("/projects/{pid}/characters/from-template")
def import_from_template(pid: str, body: FromTemplateRequest):
    try:
        project_store.get_project(pid)
    except FileNotFoundError:
        raise HTTPException(404, "Project not found")
    created = []
    for ch in body.characters:
        name = ch.get("name", "")
        if not name:
            continue
        role = ch.get("role", "main")
        background = ch.get("background", "")
        personality = ch.get("personality", {})
        config = {
            "traits": personality.get("traits", []),
            "speaking_style": personality.get("speaking_style", ""),
            "values": personality.get("values", []),
            "fears": personality.get("fears", []),
        }
        state = character_store.create_character(name, role, background, config)
        if body.mode == "full":
            mem = ch.get("memory", {})
            state["memory"] = {
                "long_term": mem.get("long_term", []),
                "short_term": mem.get("short_term", []),
            }
            state["relationships"] = ch.get("relationships", {})
            state["goals"] = ch.get("goals", {"long_term": "", "short_term": ""})
            state["emotions"] = ch.get("emotions", {"current": "平静", "intensity": 0.5})
            state["secrets"] = ch.get("secrets", [])
            state["arc"] = ch.get("arc", {"phase": "出场", "development": ""})
            character_store.save_character_state(state["id"], state)
        created.append(state)
    return {"created": created}


# --- Character Groups ---

@app.get("/projects/{pid}/character-groups")
def list_character_groups(pid: str):
    try:
        project_store.get_project(pid)
    except FileNotFoundError:
        raise HTTPException(404, "Project not found")
    return project_store.list_character_groups(pid)


@app.post("/projects/{pid}/character-groups")
def create_character_group(pid: str, body: CharacterGroupCreate):
    try:
        project_store.get_project(pid)
    except FileNotFoundError:
        raise HTTPException(404, "Project not found")
    try:
        return project_store.create_character_group(pid, body.name, body.character_ids)
    except ValueError as e:
        raise HTTPException(409, str(e))


@app.put("/projects/{pid}/character-groups/{name}")
def update_character_group(pid: str, name: str, body: CharacterGroupUpdate):
    try:
        project_store.get_project(pid)
    except FileNotFoundError:
        raise HTTPException(404, "Project not found")
    try:
        return project_store.update_character_group(
            pid, name, new_name=body.name, character_ids=body.character_ids
        )
    except KeyError:
        raise HTTPException(404, "Group not found")


@app.delete("/projects/{pid}/character-groups/{name}")
def delete_character_group(pid: str, name: str):
    try:
        project_store.get_project(pid)
    except FileNotFoundError:
        raise HTTPException(404, "Project not found")
    if not project_store.delete_character_group(pid, name):
        raise HTTPException(404, "Group not found")
    return {"deleted": True}


# --- Plan ---

@app.post("/projects/{pid}/plan")
def plan_scene(pid: str, body: PlanRequest):
    from backend.llm.client import llm_chat
    try:
        project = project_store.get_project(pid)
    except FileNotFoundError:
        raise HTTPException(404, "Project not found")

    cm = character_store.CharacterManager()
    cm.load_all()
    all_ids = cm.all_ids()
    if not all_ids:
        raise HTTPException(400, "No characters in project")

    # Build character info
    char_info_parts = []
    for cid in all_ids:
        c = cm.get(cid)
        name = c.get("name", cid)
        role = c.get("role", "main")
        char_info_parts.append(f"- ID: {cid}, 名字: {name}, 角色: {role}")
    char_info = "\n".join(char_info_parts)

    # Build previous summary (same pattern as generate)
    prev_summary = ""
    chapter_text = ""
    existing = project_store.get_chapter(pid, body.chapter_num)
    if existing:
        scenes = existing.get("scenes", [])
        chapter_text = existing.get("content", "")
        if scenes:
            parts = []
            for i, sc in enumerate(scenes[:-1]):
                parts.append(f"场景{i+1}「{sc.get('title', '')}」: {sc.get('text', '')[:80]}...")
            last = scenes[-1]
            parts.append(f"场景{len(scenes)}「{last.get('title', '')}」: {last.get('text', '')[:200]}")
            prev_summary = "\n".join(parts)

    from backend.prompts.author import AUTHOR_SYSTEM, build_author_prompt
    user_msg = build_author_prompt(
        outline=project["outline"],
        current_chapter=body.chapter_num,
        total_chapters=project["chapters"],
        current_scene=project.get("current_scene", 0) + 1,
        previous_summary=prev_summary,
        chapter_text_so_far=chapter_text,
        character_info=char_info,
    )
    result = llm_chat(AUTHOR_SYSTEM, user_msg, response_format={"type": "json_object"}, mode="author")
    return json.loads(result)

@app.get("/projects/{pid}/chapters", response_model=list[ChapterListItem])
def list_chapters(pid: str):
    try:
        project_store.get_project(pid)
    except FileNotFoundError:
        raise HTTPException(404, "Project not found")
    return project_store.list_chapters(pid)


@app.get("/projects/{pid}/chapters/{num}", response_model=ChapterResponse)
def get_chapter(pid: str, num: int):
    try:
        project_store.get_project(pid)
    except FileNotFoundError:
        raise HTTPException(404, "Project not found")
    ch = project_store.get_chapter(pid, num)
    if not ch:
        raise HTTPException(404, "Chapter not found")
    return ch


# --- Templates ---

@app.post("/templates/extract")
def extract_characters(body: TemplateExtractRequest):
    text = body.text
    if not text.strip():
        raise HTTPException(400, "文本不能为空")
    from backend.prompts.extractor import EXTRACTOR_SYSTEM, build_extraction_prompt, MERGE_SYSTEM, build_merge_prompt
    from backend.utils.chunk_splitter import detect_chapter_pattern, split_into_chunks
    from backend.llm.client import llm_chat
    import json as _json

    try:
        # Step 1: 检测章节模式
        pattern = detect_chapter_pattern(text)

        # Step 2: 切分文本
        chunks = split_into_chunks(text, pattern)

        # Step 3: 逐块提取角色
        chunks_with_chars = []
        for chunk in chunks:
            user_msg = build_extraction_prompt(chunk["text"])
            result = llm_chat(EXTRACTOR_SYSTEM, user_msg, response_format={"type": "json_object"}, mode="extraction")
            parsed = _json.loads(result)
            chars = parsed.get("characters", [])
            if chars:
                chunks_with_chars.append({
                    "index": chunk["index"],
                    "title": chunk["title"],
                    "text": chunk["text"],
                    "characters": chars,
                })

        if not chunks_with_chars:
            raise HTTPException(422, "未能从文本中提取到角色")

        # Step 4: 合并去重（多块时）
        if len(chunks_with_chars) == 1:
            final_chars = chunks_with_chars[0]["characters"]
        else:
            merge_msg = build_merge_prompt(chunks_with_chars)
            merge_result = llm_chat(MERGE_SYSTEM, merge_msg, response_format={"type": "json_object"}, mode="merge")
            merge_parsed = _json.loads(merge_result)
            final_chars = merge_parsed.get("characters", [])
            if not final_chars:
                # fallback: 用第一块的结果
                final_chars = chunks_with_chars[0]["characters"]

        # 构建章节元数据（含正文）
        chapter_meta = [
            {"index": c["index"], "title": c["title"], "text": c.get("text", ""), "character_names": [ch["name"] for ch in c.get("characters", [])]}
            for c in chunks_with_chars
        ]

        # 给每个角色加上 appears_in_chapters
        for ch in final_chars:
            appears = []
            for cm in chunks_with_chars:
                if ch["name"] in [x["name"] for x in cm.get("characters", [])]:
                    appears.append(cm["index"])
            ch["appears_in_chapters"] = appears

        return {"characters": final_chars, "source_preview": text[:200], "chapters": chapter_meta}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"提取失败: {e}")


@app.post("/templates")
def save_template(body: TemplateCreateRequest):
    if not body.name.strip():
        raise HTTPException(400, "模板名称不能为空")
    if not body.characters:
        raise HTTPException(400, "角色列表不能为空")
    source_preview = ""
    if body.characters:
        source_preview = body.characters[0].get("background", "")[:200]
    return template_store.create_template(body.name, source_preview, body.characters, body.chapters)


@app.get("/templates")
def list_templates():
    return template_store.list_templates()


@app.delete("/templates/{tid}")
def delete_template(tid: str):
    if not template_store.delete_template(tid):
        raise HTTPException(404, "Template not found")
    return {"deleted": True}


# --- Settings ---

MODEL_PRESETS = [
    {"provider": "DeepSeek", "models": [
        {"id": "deepseek-chat", "name": "DeepSeek Chat"},
        {"id": "deepseek-reasoner", "name": "DeepSeek Reasoner"},
    ]},
    {"provider": "OpenAI", "models": [
        {"id": "gpt-4o", "name": "GPT-4o"},
        {"id": "gpt-4o-mini", "name": "GPT-4o Mini"},
        {"id": "gpt-4-turbo", "name": "GPT-4 Turbo"},
        {"id": "gpt-3.5-turbo", "name": "GPT-3.5 Turbo"},
    ]},
    {"provider": "Anthropic", "models": [
        {"id": "claude-sonnet-4-20250514", "name": "Claude Sonnet 4"},
        {"id": "claude-haiku-4-5-20251001", "name": "Claude Haiku 4.5"},
    ]},
    {"provider": "Other", "models": [
        {"id": "gemini-2.0-flash", "name": "Gemini 2.0 Flash"},
        {"id": "qwen-plus", "name": "Qwen Plus"},
    ]},
]


@app.get("/settings", response_model=SettingsResponse)
def get_settings():
    return {
        "api_key_set": bool(settings.api_key),
        "model": settings.model,
        "base_url": settings.base_url,
        "model_presets": MODEL_PRESETS,
        "mode_models": settings.mode_models,
        "available_models": [],
    }


@app.put("/settings", response_model=SettingsResponse)
def update_settings(body: SettingsUpdate):
    if body.api_key is not None:
        settings.api_key = body.api_key
    if body.model is not None:
        settings.model = body.model
    if body.base_url is not None:
        settings.base_url = body.base_url
    if body.mode_models is not None:
        settings.mode_models = body.mode_models
    settings.persist()
    return {
        "api_key_set": bool(settings.api_key),
        "model": settings.model,
        "base_url": settings.base_url,
        "model_presets": MODEL_PRESETS,
        "mode_models": settings.mode_models,
        "available_models": [],
    }


@app.post("/settings/test-connection")
def test_connection(body: TestConnectionRequest = None):
    api_key = (body.api_key if body and body.api_key is not None else None) or settings.api_key
    base_url = (body.base_url if body and body.base_url is not None else None) or settings.base_url
    model = (body.model if body and body.model is not None else None) or settings.model

    if not api_key:
        raise HTTPException(400, "未设置 API Key")
    try:
        client = OpenAI(api_key=api_key, base_url=base_url)
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": "Hi"}],
        )
        msg = resp.choices[0].message if resp.choices else None
        preview = (msg.content or getattr(msg, 'reasoning_content', None) or "(empty)")[:80] if msg else "(empty)"
        return {
            "ok": True,
            "model": model,
            "base_url": base_url,
            "response_preview": preview,
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}


@app.get("/settings/models")
def list_available_models():
    from backend.llm.client import list_models
    models = list_models()
    if not models:
        return {"models": [], "note": "API 不支持模型列表，使用预设模型"}
    return {"models": models}

@app.post("/projects/{pid}/generate")
async def generate(pid: str, body: GenerateRequest):
    try:
        project = project_store.get_project(pid)
    except FileNotFoundError:
        raise HTTPException(404, "Project not found")

    queue = asyncio.Queue()
    loop = asyncio.get_event_loop()

    def run_graph():
        try:
            cm = character_store.CharacterManager()
            cm.load_all()

            if not cm.all_ids():
                asyncio.run_coroutine_threadsafe(
                    queue.put({"event": "error", "data": {"message": "No characters in project"}}),
                    loop,
                ).result()
                asyncio.run_coroutine_threadsafe(queue.put(None), loop).result()
                return

            graph = build_novel_graph(cm.get, cm.update_state)

            # Filter by user-selected character_ids (empty = use all)
            if body.character_ids:
                selected_ids = [cid for cid in body.character_ids if cm.get(cid)]
                if not selected_ids:
                    asyncio.run_coroutine_threadsafe(
                        queue.put({"event": "error", "data": {"message": "No valid characters in selection"}}),
                        loop,
                    ).result()
                    asyncio.run_coroutine_threadsafe(queue.put(None), loop).result()
                    return
            else:
                selected_ids = cm.all_ids()

            # Build character info for Director prompt (only selected characters)
            char_info_parts = []
            for cid in selected_ids:
                c = cm.get(cid)
                name = c.get("name", cid)
                role = c.get("role", "main")
                char_info_parts.append(f"- ID: {cid}, 名字: {name}, 角色: {role}")
            char_info = "\n".join(char_info_parts)

            # Build previous summary from ALL existing scenes + titles
            prev_summary = ""
            chapter_text = ""
            existing = project_store.get_chapter(pid, body.chapter_num)
            if existing:
                scenes = existing.get("scenes", [])
                chapter_text = existing.get("content", "")
                if scenes:
                    # Summarize all scenes so far (titles + last scene detail)
                    parts = []
                    for i, sc in enumerate(scenes[:-1]):
                        parts.append(f"场景{i+1}「{sc.get('title', '')}」: {sc.get('text', '')[:80]}...")
                    last = scenes[-1]
                    parts.append(f"场景{len(scenes)}「{last.get('title', '')}」: {last.get('text', '')[:200]}")
                    prev_summary = "\n".join(parts)

            initial = {
                "project_id": pid,
                "outline": project["outline"],
                "total_chapters": project["chapters"],
                "current_chapter": body.chapter_num,
                "current_scene": project.get("current_scene", 0) + 1,
                "previous_scene_summary": prev_summary,
                "chapter_text_so_far": chapter_text,
                "scene_brief": {"characters": selected_ids, "character_info": char_info},
                "character_fragments": [],
                "autonomy_mode": body.autonomy_mode,
                "plan_direction": body.plan_direction,
            }

            # Emit start event
            is_autonomous = body.autonomy_mode == "autonomous"
            total_steps = 7 if is_autonomous else 6

            asyncio.run_coroutine_threadsafe(
                queue.put({"event": "step", "data": {"step": 0, "total": total_steps, "agent": "Graph", "status": "started"}}),
                loop,
            ).result()

            # Track which stages have been reported to avoid duplicates
            reported = set()

            # Run graph synchronously, emit state updates
            for event in graph.stream(initial, stream_mode="values"):
                if isinstance(event, dict):
                    if event.get("character_intents") and "intents" not in reported:
                        reported.add("intents")
                        asyncio.run_coroutine_threadsafe(
                            queue.put({"event": "step", "data": {"step": 1, "total": total_steps, "agent": "Intent", "status": "done"}}),
                            loop,
                        ).result()
                    if event.get("scene_brief") and "scene_brief" not in reported:
                        reported.add("scene_brief")
                        step_num = 2 if is_autonomous else 1
                        agent_name = "Mediator" if is_autonomous else "Director"
                        asyncio.run_coroutine_threadsafe(
                            queue.put({"event": "step", "data": {"step": step_num, "total": total_steps, "agent": agent_name, "status": "done"}}),
                            loop,
                        ).result()
                    if event.get("character_fragments") and "fragments" not in reported:
                        reported.add("fragments")
                        step_num = 3 if is_autonomous else 2
                        asyncio.run_coroutine_threadsafe(
                            queue.put({"event": "step", "data": {"step": step_num, "total": total_steps, "agent": "Characters", "status": "done"}}),
                            loop,
                        ).result()
                    if event.get("narrator_text") and "narrator" not in reported:
                        reported.add("narrator")
                        step_num = 4 if is_autonomous else 3
                        asyncio.run_coroutine_threadsafe(
                            queue.put({"event": "step", "data": {"step": step_num, "total": total_steps, "agent": "Narrator", "status": "done"}}),
                            loop,
                        ).result()
                    if event.get("revised_text") and "editor" not in reported:
                        reported.add("editor")
                        step_num = 5 if is_autonomous else 4
                        asyncio.run_coroutine_threadsafe(
                            queue.put({"event": "step", "data": {"step": step_num, "total": total_steps, "agent": "Editor", "status": "done"}}),
                            loop,
                        ).result()
                    # Final result (look for both persistence output)
                    if event.get("word_count"):
                        text = event.get("revised_text") or event.get("narrator_text", "")
                        if text:
                            asyncio.run_coroutine_threadsafe(
                                queue.put({"event": "content", "data": {"chapter": body.chapter_num, "scene": event.get("current_scene", 1), "text": text}}),
                                loop,
                            ).result()
                        asyncio.run_coroutine_threadsafe(
                            queue.put({"event": "complete", "data": {"chapter": body.chapter_num, "word_count": event["word_count"]}}),
                            loop,
                        ).result()

            asyncio.run_coroutine_threadsafe(queue.put(None), loop).result()
        except Exception as e:
            import traceback
            traceback.print_exc()
            asyncio.run_coroutine_threadsafe(
                queue.put({"event": "error", "data": {"message": str(e)}}), loop
            ).result()
            asyncio.run_coroutine_threadsafe(queue.put(None), loop).result()

    thread = Thread(target=run_graph, daemon=True)
    thread.start()

    async def event_generator():
        while True:
            data = await queue.get()
            if data is None:
                break
            yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


# --- Frontend Static Files ---
# Serve frontend/src directly so the app works without rebuilding the Tauri exe

FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../frontend/src"))


@app.get("/")
def serve_index():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))


@app.get("/{path:path}")
async def serve_static(path: str):
    file_path = os.path.join(FRONTEND_DIR, path)
    if os.path.isfile(file_path):
        return FileResponse(file_path)
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.server:app", host="0.0.0.0", port=settings.port, reload=True, reload_dirs=["backend"])
