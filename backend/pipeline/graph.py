"""
LangGraph pipeline definition.

Flow:
  START
    -> detect_literacy
    -> extract_symptoms
    -> check_safety  [conditional: if triggered -> END, else continue]
    -> retrieve_hybrid  (runs KG + ES in parallel internally)
    -> classify_urgency  (uses KG diseases from retriever for better accuracy)
    -> generate_response  (includes claim verification)
    -> END

The Safety Guardian fires after symptom extraction so it has structured
symptom data available, not just the raw free-text input. This prevents
false positives from casual mentions of pain keywords.
"""

from langgraph.graph import StateGraph, START, END
from pipeline.state import PipelineState
from agents.safety_guardian import check_safety
from agents.symptom_extractor import extract_symptoms
from agents.urgency_classifier import classify_urgency
from agents.hybrid_retriever import retrieve_hybrid
from agents.response_generator import generate_response
import time


async def detect_literacy(state: PipelineState) -> dict:
    """
    In the PoC, literacy tier comes directly from the client.
    In the real app, this node would infer it from the user's writing
    using a small classifier or a prompted LLM call.
    """
    t0 = time.monotonic()
    return {
        "agent_timings": {
            **state.get("agent_timings", {}),
            "detect_literacy": round((time.monotonic() - t0) * 1000),
        }
    }


def _safety_router(state: PipelineState) -> str:
    if state.get("safety_triggered"):
        return "safety_stop"
    return "continue"


def build_graph() -> StateGraph:
    builder = StateGraph(PipelineState)

    builder.add_node("detect_literacy", detect_literacy)
    builder.add_node("extract_symptoms", extract_symptoms)
    builder.add_node("check_safety", check_safety)
    builder.add_node("retrieve_hybrid", retrieve_hybrid)
    builder.add_node("classify_urgency", classify_urgency)
    builder.add_node("generate_response", generate_response)

    builder.add_edge(START, "detect_literacy")
    builder.add_edge("detect_literacy", "extract_symptoms")
    builder.add_edge("extract_symptoms", "check_safety")

    builder.add_conditional_edges(
        "check_safety",
        _safety_router,
        {
            "safety_stop": END,
            "continue": "retrieve_hybrid",
        },
    )

    # retrieve_hybrid first so classify_urgency gets KG disease hypotheses
    builder.add_edge("retrieve_hybrid", "classify_urgency")
    builder.add_edge("classify_urgency", "generate_response")
    builder.add_edge("generate_response", END)

    return builder.compile()


# compile once at import time
pipeline = build_graph()
