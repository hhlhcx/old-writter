from langgraph.graph import StateGraph, START, END
from backend.graph.state import NovelState
from backend.graph.nodes.director import director_node, fan_out_characters
from backend.graph.nodes.character import make_character_node, make_intent_node, make_reflect_node
from backend.graph.nodes.mediator import mediator_node
from backend.graph.nodes.narrator import narrator_node
from backend.graph.nodes.editor import editor_node
from backend.graph.nodes.persistence import make_persistence_node


def route_by_mode(state: NovelState) -> str:
    if state.get("autonomy_mode") == "autonomous":
        return "character_intent"
    return "director"


def fan_out_intents(state: NovelState):
    """Fan-out to character intent nodes (autonomous mode)."""
    from langgraph.types import Send

    all_char_ids = state.get("scene_brief", {}).get("characters", [])
    outline = state.get("outline", "")
    previous_summary = state.get("previous_scene_summary", "")
    chapter_text = state.get("chapter_text_so_far", "")

    sends = []
    for cid in all_char_ids:
        sends.append(Send(
            "character_intent",
            {
                "scene_brief": {},
                "character_id": cid,
                "outline": outline,
                "previous_scene_summary": previous_summary,
                "chapter_text_so_far": chapter_text,
                "character_fragments": [],
            }
        ))
    return sends


def build_novel_graph(get_character, update_character=None) -> StateGraph:
    builder = StateGraph(NovelState)

    # Shared nodes
    builder.add_node("character_agent", make_character_node(get_character))
    builder.add_node("narrator", narrator_node)
    builder.add_node("editor", editor_node)
    builder.add_node("reflect", make_reflect_node(get_character, update_character))
    builder.add_node("persistence", make_persistence_node(get_character))

    # Director-mode nodes
    builder.add_node("director", director_node)

    # Autonomous-mode nodes
    builder.add_node("character_intent", make_intent_node(get_character))
    builder.add_node("mediator", mediator_node)

    # START → route by mode
    builder.add_conditional_edges(START, route_by_mode, {
        "director": "director",
        "character_intent": "character_intent",
    })

    # Director path: director → fan-out → character_agent
    builder.add_conditional_edges("director", fan_out_characters, ["character_agent"])

    # Autonomous path: character_intent → mediator → fan-out → character_agent
    builder.add_edge("character_intent", "mediator")
    builder.add_conditional_edges("mediator", fan_out_characters, ["character_agent"])

    # Shared downstream
    builder.add_edge("character_agent", "narrator")
    builder.add_edge("narrator", "editor")
    builder.add_edge("editor", "reflect")
    builder.add_edge("reflect", "persistence")
    builder.add_edge("persistence", END)

    return builder.compile()
