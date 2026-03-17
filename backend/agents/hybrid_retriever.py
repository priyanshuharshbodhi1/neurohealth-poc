"""
Hybrid Retriever agent.

Runs two retrieval passes in parallel:
  1. Elasticsearch hybrid search (BM25 + kNN via RRF) against the MedlinePlus index
  2. Knowledge graph traversal to find related diseases and specialist recommendations

Both results are merged into state and passed to the Response Generator.
The query fed to ES is built from the structured symptom struct rather than
the raw user input — this significantly improves precision because the LLM
already normalized "my stomach kills me" into "abdominal_pain, severity 7".
"""

import time
import asyncio
from pipeline.state import PipelineState
from search.es_client import hybrid_search, embed_text
from knowledge_graph.medical_kg import get_kg
from config import get_settings

settings = get_settings()


def _build_search_query(symptoms: dict) -> str:
    """
    Constructs a descriptive query from the extracted symptom struct.
    Combining location + character + associated symptoms gives better
    embedding coverage than a single-word symptom name.
    """
    parts = []
    if symptoms.get("location"):
        parts.append(symptoms["location"])
    if symptoms.get("character"):
        parts.append(symptoms["character"])
    if symptoms.get("associated_symptoms"):
        parts.extend(symptoms["associated_symptoms"][:3])
    return " ".join(parts) if parts else symptoms.get("location", "general health")


async def retrieve_hybrid(state: PipelineState) -> dict:
    t0 = time.monotonic()
    symptoms = state.get("extracted_symptoms", {})
    kg = get_kg()

    query_text = _build_search_query(symptoms)

    # run ES embedding + KG traversal in parallel — no reason to wait on one for the other
    symptom_terms = [symptoms.get("location", "")] + symptoms.get("associated_symptoms", [])
    embedding_task = embed_text(query_text)
    kg_diseases_task = asyncio.get_event_loop().run_in_executor(
        None, kg.find_related_diseases, symptom_terms
    )
    kg_subgraph_task = asyncio.get_event_loop().run_in_executor(
        None, kg.get_subgraph_for_display, symptom_terms
    )

    embedding, kg_diseases, kg_subgraph = await asyncio.gather(
        embedding_task, kg_diseases_task, kg_subgraph_task
    )

    # ES hybrid search
    docs = await hybrid_search(query_text, embedding, k=settings.retrieval_top_k)

    # specialist recommendations from KG
    disease_ids = [d["disease_id"] for d in kg_diseases]
    specialists = await asyncio.get_event_loop().run_in_executor(
        None, kg.get_specialist_recommendations, disease_ids
    )

    return {
        "retrieved_documents": [d.model_dump() for d in docs],
        "related_diseases": kg_diseases,
        "kg_relationships": specialists,
        "kg_subgraph": kg_subgraph,
        "agent_timings": {
            **state.get("agent_timings", {}),
            "retrieve_hybrid": round((time.monotonic() - t0) * 1000),
        },
    }
