from langgraph.graph import StateGraph, START, END

from agent.state import AgentState, DesignRequirements
from agent.nodes import (
    chat_node,
    extract_node,
    check_complete_node,
    plant_node,
    report_node,
    image_prompt_node,
    image_gen_node,
)


def route_after_check(state: AgentState) -> str:
    """Route to chat_node if incomplete, or plant_node if complete."""
    if state.get("requirements_complete"):
        return "plant_node"
    return "chat_node"


def build_graph() -> StateGraph:
    graph = StateGraph(AgentState)

    # Register nodes
    graph.add_node("chat_node", chat_node)
    graph.add_node("extract_node", extract_node)
    graph.add_node("check_complete_node", check_complete_node)
    graph.add_node("plant_node", plant_node)
    graph.add_node("report_node", report_node)
    graph.add_node("image_prompt_node", image_prompt_node)
    graph.add_node("image_gen_node", image_gen_node)

    # Entry point → chat
    graph.add_edge(START, "chat_node")

    # chat → extract → check
    graph.add_edge("chat_node", "extract_node")
    graph.add_edge("extract_node", "check_complete_node")

    # check → conditional: loop back to chat or proceed to generation
    graph.add_conditional_edges(
        "check_complete_node",
        route_after_check,
        {
            "chat_node": "chat_node",
            "plant_node": "plant_node",
        },
    )

    # Generation pipeline
    graph.add_edge("plant_node", "report_node")
    graph.add_edge("report_node", "image_prompt_node")
    graph.add_edge("image_prompt_node", "image_gen_node")
    graph.add_edge("image_gen_node", END)

    return graph.compile()


# Singleton compiled graph
landscape_graph = build_graph()
