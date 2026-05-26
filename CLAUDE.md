# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Writter is an AI novel-writing desktop app. A LangGraph multi-agent pipeline generates scenes where each character has independent AI personality and memory. Backend is FastAPI + LangGraph; frontend is Tauri 2.0 with vanilla JS (no framework, no build step).

### Interactive Workflow

Generation follows a two-layer interactive flow:

1. **Character selection** (mandatory) — user selects which characters participate, optionally saved as named "character groups" (presets)
2. **AI Story Planning** (optional) — user can invoke the Author Agent to get 2-3 plot direction proposals, each tagged with a recommended execution mode (director/autonomous)
3. **Execution** — the chosen direction (if any) is injected as `plan_direction` into the LangGraph pipeline; the selected character IDs filter which characters are dispatched

## Commands

```bash
# Backend (run from project root — required for package imports)
python -m backend.server          # uvicorn on port 18237 with reload

# Frontend dev
cd frontend && npm run dev        # tauri dev (hot-reload WebView)

# One-click production launch
start.bat                         # starts backend + launches compiled exe

# Install Python deps
pip install -r backend/requirements.txt
```

There are no tests, linter, or formatter configured.

## Architecture

### Agent Pipeline (LangGraph StateGraph)

Two execution modes controlled by `autonomy_mode` in `GenerateRequest`:

**Director mode** (default):
```
START → director → [Send fan-out] → character_agent → narrator → editor → reflect → persistence → END
```

**Autonomous mode**:
```
START → character_intent → mediator → [Send fan-out] → character_agent → narrator → editor → reflect → persistence → END
```

- **director** — outputs a `scene_brief` JSON, then `fan_out_characters()` returns `list[Send]` to dispatch parallel character nodes
- **character_intent** (factory: `make_intent_node`) — each character independently decides what to do
- **mediator** — reconciles character intents into a coherent scene brief
- **character_agent** (factory: `make_character_node`) — one instance per character via Send, returns fragment to `character_fragments` list (reducer: `operator.add`)
- **narrator** — weaves fragments into narrative
- **editor** — reviews and polishes
- **reflect** (factory: `make_reflect_node`) — post-scene memory/emotion update for main characters only
- **persistence** (factory: `make_persistence_node`) — saves chapter JSON + updates character state on disk

State type: `NovelState` in `backend/graph/state.py`. Graph compiled in `backend/graph/builder.py`.

### LLM Integration

`backend/llm/client.py` wraps the `openai` SDK pointed at DeepSeek's API (not OpenAI). All LLM calls go through `llm_chat()`. Prompts are in `backend/prompts/` — one module per agent role.

**Per-mode model routing**: `llm_chat(system, user, mode="director")` resolves the model via `get_model(mode)` in `config.py`. Each of the 11 functional modes can use a different model, configured in `settings.mode_models`. Unset modes fall back to the global default.

| Mode | Used by |
|------|---------|
| `pattern_detection` | `chunk_splitter.py` — chapter pattern detection |
| `extraction` | `server.py` — character extraction from text |
| `merge` | `server.py` — merge characters across chunks |
| `author` | `author.py` — story analysis & plot direction proposals |
| `director` | `director.py` — scene planning |
| `character` | `character.py` — character roleplay |
| `intent` | `character.py` — character intent (autonomous mode) |
| `reflect` | `character.py` — post-scene reflection |
| `mediator` | `mediator.py` — intent reconciliation |
| `narrator` | `narrator.py` — narrative writing |
| `editor` | `editor.py` — text polishing |

### Storage

File-based JSON (no database). Paths configured in `backend/config.py`:
- `data/projects/{id}/meta.json` + `data/projects/{id}/output/chapter_XXX.json`
  - `meta.json` also stores `character_groups: dict[str, list[str]]` — named presets of character IDs
- `data/characters/{char_id}.json`
- `data/templates/{tid}.json` — character templates with chapter text

### API Server

`backend/server.py` — 27 REST endpoints + 1 SSE streaming endpoint (`POST /projects/{pid}/generate`). The SSE bridge runs LangGraph sync streaming in a `Thread`, bridging to async via `asyncio.Queue`.

**Character group endpoints:**
- `GET /projects/{pid}/character-groups` — list all groups (dict of name→id-list)
- `POST /projects/{pid}/character-groups` — create a group
- `PUT /projects/{pid}/character-groups/{name}` — update group name or members
- `DELETE /projects/{pid}/character-groups/{name}` — delete a group

**Author Agent (story planning):**
- `POST /projects/{pid}/plan` — synchronous endpoint, calls `build_author_prompt()` → `llm_chat(mode="author")` → returns JSON with `analysis` + 2-3 `options` (each with title, summary, suggested_mode, characters, key_events, tone, story_impact)

**Generate request** accepts optional fields:
- `character_ids: list[str]` — filter to selected characters (empty = all characters for backward compat)
- `plan_direction: str` — user-chosen plot direction injected into the director prompt

### Template System (Character Extraction)

Import novel text → AI splits by chapters → extracts characters per chunk → merges/deduplicates → saves as reusable template.

Flow: `POST /templates/extract` → AI pattern detection (`chunk_splitter.py`) → regex split → per-chunk LLM extraction → merge → `POST /templates` to save. Templates include full chapter text for later import into projects.

### Frontend

Vanilla JS SPA in `frontend/src/`. Hash-based router in `app.js` dynamically imports page modules from `pages/`. API client in `api.js` targets `http://localhost:18237`. Dark theme CSS (Tokyo Night palette) in `styles.css`.

Pages: `home.js` (project list), `editor.js` (3-column scene viewer + character selection + AI story planning + generation), `characters.js` (character grid), `templates.js` (novel import + character extraction), `settings.js` (API + per-mode model config).

### Editor Page (`editor.js`) Features

- **Character picker** — modal with group presets, role-grouped checkboxes (main/supporting), save-as-group
- **AI Story Planner** — calls `/plan` endpoint, shows analysis text + clickable direction cards; selecting a card auto-switches mode (director/autonomous) and stores `plan_direction`
- **Generation** — validates characters selected, sends SSE request with `character_ids` + `plan_direction`, shows step progress bar (steps differ by mode), clears consumed plan direction on success

### Tauri

`frontend/src-tauri/` — Tauri 2.0 with minimal Rust (`main.rs` is just bootstrap). No custom Tauri commands; frontend talks directly to the backend HTTP API. Built binary at `target/release/writter.exe`.

## Key Files

| File | Purpose |
|------|---------|
| `backend/graph/builder.py` | Graph topology definition (two execution modes) |
| `backend/graph/state.py` | NovelState TypedDict (shared state) |
| `backend/llm/client.py` | LLM call wrapper with retry/parse + `list_models()` |
| `backend/config.py` | Settings + `get_model(mode)` per-mode routing |
| `backend/server.py` | All API endpoints + SSE stream |
| `backend/utils/chunk_splitter.py` | AI chapter pattern detection + text splitting |
| `backend/prompts/extractor.py` | Character extraction + merge prompts |
| `backend/storage/project_store.py` | Project CRUD + character group CRUD (group presets in meta.json) |
| `backend/storage/template_store.py` | Template CRUD (characters + chapter text) |
| `backend/prompts/author.py` | Author Agent — story analysis & plot direction proposal prompt |
| `backend/prompts/director.py` | Director scene planning prompt (accepts `plan_direction` injection) |
| `backend/graph/nodes/director.py` | Director node (reads `plan_direction` from state) |
| `backend/models/data.py` | Pydantic models including `CharacterGroupCreate`, `PlanRequest`, extended `GenerateRequest` |
| `frontend/src/api.js` | Frontend API client (includes character group + plan + extended generate) |
| `frontend/src/pages/editor.js` | Editor UI with character picker, AI story planner, progress bar |
| `frontend/src/pages/templates.js` | Novel import + character extraction UI |
| `frontend/src/pages/settings.js` | Per-mode model configuration UI |
| `frontend/src/app.js` | SPA router |
| `.env` | API key, model, base URL, port |

## Conventions

- All Python imports use `backend.xxx` package paths — always run from project root
- Backend port is 18237 (hardcoded in `config.py`, `api.js`, `start.bat`)
- Character nodes use factory functions (`make_*`) that close over `get_character`/`update_character` callables
- All `llm_chat()` calls must pass `mode=` for per-model routing; modes defined in `server.py` MODE_DEFS equivalent
- LLM responses expected as JSON; `_parse_json()` handles markdown-wrapped JSON and stray text
- `.env` contains real API keys — do not commit or expose
- **Author Agent** is a standalone synchronous endpoint (`/plan`), NOT a LangGraph node. It returns `analysis` + `options`; user picks an option → text stored as `plan_direction` → injected into the director prompt as a plain-text section. This avoids mid-graph human-in-the-loop complexity.
- **Character groups** are stored as `dict[str, list[str]]` in `meta.json` under key `"character_groups"`. Empty `character_ids` in `GenerateRequest` means "use all characters" (backward compatible).
