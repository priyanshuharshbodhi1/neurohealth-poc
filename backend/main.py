"""
FastAPI entry point.

POST /api/chat/stream   -> SSE stream, runs the full LangGraph pipeline
POST /api/chat/regen    -> regenerate the last response at a different literacy tier
GET  /api/health        -> liveness check (ES + model)
POST /api/ingest        -> trigger MedlinePlus ingestion (background task)
"""

import json
import asyncio
import time
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from config import get_settings
from models import ChatRequest, RegenerateRequest, HealthCheckResponse, LiteracyTier
from pipeline.graph import pipeline
from pipeline.state import PipelineState
from agents.response_generator import generate_response as run_response_agent
from search.es_client import setup_index, health_check as es_health
from knowledge_graph.medical_kg import get_kg

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # warm up the KG and the embedding model at startup so the first request isn't slow
    logger.info("Loading knowledge graph...")
    get_kg()
    logger.info("Setting up Elasticsearch index...")
    try:
        await setup_index()
    except Exception as e:
        logger.warning("ES setup skipped: %s", e)
    yield


app = FastAPI(title="NeuroHealth API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── SSE helpers ──────────────────────────────────────────────────────────────

def sse(event_type: str, data: dict) -> str:
    payload = {"type": event_type, **data}
    return f"data: {json.dumps(payload)}\n\n"


# ── Pipeline streaming ────────────────────────────────────────────────────────

async def stream_pipeline(request: ChatRequest):
    """
    Runs the LangGraph graph and yields SSE events as each node completes.
    LangGraph's astream(stream_mode="updates") yields {node_name: node_output}
    dicts as each node finishes, which maps perfectly to our agent_start/complete events.
    """
    initial_state: PipelineState = {
        "user_input": request.message,
        "literacy_tier": request.literacy_tier,
        "conversation_history": [m.model_dump() for m in request.conversation_history],
        "safety_triggered": False,
        "agent_timings": {},
    }

    node_start_times: dict[str, float] = {}

    # LangGraph streams node outputs one at a time as they complete
    async for chunk in pipeline.astream(initial_state, stream_mode="updates"):
        for node_name, node_output in chunk.items():
            # send agent_start when we first see a node (inferred from the order)
            # and agent_complete right after with its output
            yield sse("agent_start", {"agent": node_name, "ts": time.time()})

            # small delay so the UI can show the "in progress" state briefly
            await asyncio.sleep(0.05)

            duration_ms = node_output.get("agent_timings", {}).get(node_name, 0)

            # filter what we send to the client — no need to echo back huge source blobs
            client_output = _sanitize_node_output(node_name, node_output)

            yield sse(
                "agent_complete",
                {"agent": node_name, "output": client_output, "duration_ms": duration_ms},
            )

            # safety short-circuit: send the safety response and stop
            if node_name == "check_safety" and node_output.get("safety_triggered"):
                yield sse(
                    "safety_triggered",
                    {
                        "response": node_output.get("safety_response", ""),
                        "red_flags": node_output.get("red_flags_found", []),
                    },
                )
                yield "data: [DONE]\n\n"
                return

    # pipeline ran to completion — send the final consolidated event
    # we need to re-run through the stream to collect the final state
    # LangGraph's astream doesn't give us final state directly in update mode,
    # so we use ainvoke to get it cleanly
    final_state = await pipeline.ainvoke(initial_state)

    yield sse(
        "pipeline_complete",
        {
            "final_response": final_state.get("final_response", ""),
            "urgency": final_state.get("urgency_assessment"),
            "symptoms": final_state.get("extracted_symptoms"),
            "sources": [
                {"title": d["title"], "url": d["url"], "score": d["rrf_score"]}
                for d in (final_state.get("retrieved_documents") or [])
            ],
            "kg_subgraph": final_state.get("kg_subgraph"),
            "related_diseases": final_state.get("related_diseases"),
            "specialists": final_state.get("kg_relationships"),
            "claim_verifications": final_state.get("claim_verifications"),
            "confidence_score": final_state.get("confidence_score"),
            "literacy_tier": str(request.literacy_tier),
            "safety_triggered": final_state.get("safety_triggered", False),
        },
    )
    yield "data: [DONE]\n\n"


def _sanitize_node_output(node_name: str, output: dict) -> dict:
    """Strip large fields that don't need to go to the client mid-stream."""
    if node_name == "retrieve_hybrid":
        return {
            "doc_count": len(output.get("retrieved_documents", [])),
            "disease_count": len(output.get("related_diseases", [])),
        }
    if node_name == "generate_response":
        return {
            "confidence_score": output.get("confidence_score"),
            "claim_count": len(output.get("claim_verifications", [])),
        }
    # for other nodes, strip agent_timings and send the rest
    return {k: v for k, v in output.items() if k not in ("agent_timings",) and v is not None}


# ── Routes ────────────────────────────────────────────────────────────────────

@app.post("/api/chat/stream")
async def chat_stream(request: ChatRequest):
    return StreamingResponse(
        stream_pipeline(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


@app.post("/api/chat/regen")
async def regenerate(request: RegenerateRequest):
    """
    Regenerate the last response at a different literacy tier without
    re-running the full pipeline. The client sends the cached pipeline outputs.
    """
    state: PipelineState = {
        "user_input": "",
        "literacy_tier": request.literacy_tier,
        "conversation_history": [],
        "extracted_symptoms": request.extracted_symptoms,
        "urgency_assessment": request.urgency_assessment,
        "retrieved_documents": request.retrieved_documents,
        "kg_relationships": request.kg_relationships,
        "safety_triggered": False,
        "agent_timings": {},
    }

    result = await run_response_agent(state)

    return {
        "final_response": result.get("final_response", ""),
        "claim_verifications": result.get("claim_verifications", []),
        "confidence_score": result.get("confidence_score", 0.0),
        "literacy_tier": str(request.literacy_tier),
    }


@app.get("/api/health", response_model=HealthCheckResponse)
async def health():
    es_ok = await es_health()
    return HealthCheckResponse(
        status="ok" if es_ok else "degraded",
        elasticsearch="connected" if es_ok else "unreachable",
        model=settings.llm_model,
    )


@app.post("/api/ingest")
async def ingest(background_tasks: BackgroundTasks):
    from data.ingest import run_ingestion
    background_tasks.add_task(run_ingestion)
    return {"status": "ingestion started in background"}
