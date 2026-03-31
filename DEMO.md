# NeuroHealth PoC

A multi-agent health assistant with hybrid GraphRAG, hallucination detection, and adaptive
health literacy. Built as a proof-of-concept for the GSoC 2026 NeuroHealth project under UCSC OSPO.

---

## What This Demonstrates

This PoC is intentionally scoped to show the parts of the architecture that are hardest to hand-wave:
the multi-agent pipeline running in real time, hybrid Elasticsearch retrieval, and the literacy toggle
doing an actual regeneration call, not a CSS change.

---

## Setup

### Prerequisites

- Docker and Docker Compose
- An OpenAI API key
- Node.js 20+ and Python 3.11+ (for local dev without Docker)

### Quickstart

```bash
cp .env.example .env
# paste your OPENAI_API_KEY into .env

make up           # starts Elasticsearch + backend + frontend
make ingest       # fetches MedlinePlus topics into Elasticsearch (run once)
```

Open http://localhost:3000.

### Local dev (faster iteration)

```bash
make es                  # only Elasticsearch in Docker
make install-backend
make backend             # FastAPI on :8000

cd frontend
npm install && npm run dev  # Next.js on :3000
```

---

## Architecture

```
User Input
    |
[Health Literacy Detector]   — classifies user into lay / semi / clinical
    |
[Symptom Extractor]          — structured NER via OpenAI structured outputs
    |
[Safety Guardian]            — regex + LLM red flag check (runs as conditional branch)
    |                          short-circuits to emergency response if triggered
[Hybrid Retriever]           — parallel: ES hybrid search (BM25 + kNN + RRF) + KG traversal
    |
[Urgency Classifier]         — ESI-grounded 5-level triage, informed by KG disease hypotheses
    |
[Response Generator]         — literacy-adapted response + inline claim verification
    |
SSE stream to frontend       — each node fires agent_start / agent_complete events
```

### Elasticsearch

Documents from MedlinePlus are indexed with both a `text` field (BM25) and a `dense_vector`
field (384-dim sentence-transformer embeddings). At query time, Elasticsearch runs both searches
and combines results via Reciprocal Rank Fusion (RRF), which outperforms manual score combination
because it operates on rank positions rather than raw scores.

Index: `medical_knowledge`
Embedding model: `all-MiniLM-L6-v2` (swap for `pritamdeka/S-PubMedBert-MS-MARCO` in production)

### Medical Knowledge Graph

NetworkX DiGraph with ~60 nodes (symptoms, diseases, specialists) and ~100 edges.
Edge types: `symptom_of` (weighted probability), `refer_to`, `contraindicated_with`.
Data follows UMLS concept naming so migration to Neo4j is a backend swap.

The KG is used in two places:
1. Hybrid Retriever: find related diseases and specialist recommendations from extracted symptoms
2. Response Generator: inject disease hypotheses into the urgency classifier prompt

### LangGraph Pipeline

`pipeline/graph.py` defines a `StateGraph` with six nodes. The Safety Guardian is a
conditional edge: if it fires, the graph routes to END and emits a `safety_triggered` SSE event.
Otherwise the pipeline continues normally.

LangGraph's `astream(stream_mode="updates")` yields node outputs one at a time as they complete,
which the SSE endpoint forwards to the frontend. This is what drives the real-time agent tracker.

---

## UI Features

### Agent Pipeline Tracker (left sidebar)

Shows each agent's status in real time: pending (gray circle), running (animated teal spinner),
done (green check with elapsed time and a brief output summary). The Safety Guardian has a
separate indicator showing it is always active.

This is the most important thing to show a mentor. It proves the pipeline is real and not
a single large LLM call.

### Urgency Badge

Appears as soon as the Urgency Classifier finishes, before the full response is ready.
Five levels with distinct colors: Emergency (red), Urgent Care (orange), Same Day (yellow),
Schedule (blue), Self-Care (green). Includes ESI level and recommended action.

### Source Cards (Perplexity-style)

Horizontal strip of MedlinePlus source cards appears above the response text.
Each card shows the document title and links to the original MedlinePlus page.

### Symptom Card (collapsible)

Shows the structured output of the Symptom Extractor: onset, location, character, severity,
associated symptoms. Lets the user verify the system understood them correctly before acting
on the response.

### Claim Verification

Color-coded inline verification of factual claims in the response:
- Green: claim found in knowledge graph or retrieved documents
- Yellow: partial keyword overlap, marked uncertain
- Red: no supporting source found

### Health Literacy Toggle

Three-position switch in the header: Lay, Semi, Clinical.
Switching tiers on an existing response calls `/api/chat/regen`, which replays only the
Response Generator with the new literacy instruction and returns a different formulation of the
same facts. The urgency badge and sources do not change.

### Confidence Meter

A small progress bar below each response showing the composite confidence score (0-1).
Computed from retrieval coverage, source agreement, and claim verification ratio.

### Safety Override Banner

When the Safety Guardian fires, the entire response area is replaced by a red banner with
call-to-action buttons for 911 and the 988 Crisis Line. The normal response is suppressed.

---

## API Reference

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/chat/stream` | POST | SSE stream, runs full pipeline |
| `/api/chat/regen` | POST | Regenerate response at different literacy tier |
| `/api/health` | GET | Elasticsearch + model status |
| `/api/ingest` | POST | Trigger MedlinePlus ingestion (background) |

### SSE Event Types

| Event | When | Payload |
|-------|------|---------|
| `agent_start` | Node begins | `{agent, ts}` |
| `agent_complete` | Node finishes | `{agent, output, duration_ms}` |
| `safety_triggered` | Guardian fires | `{response, red_flags}` |
| `pipeline_complete` | All done | Full result object |
| `error` | Any failure | `{message}` |

---

## What Is Left for GSoC

This PoC covers the skeleton of the architecture. The GSoC project extends it with:

- UMLS Metathesaurus integration for the knowledge graph (replacing the hand-coded seed data)
- Formal MedHallu benchmark evaluation of the claim verifier
- ESI protocol scenario evaluation of the urgency classifier reviewed by a healthcare professional
- Demographic bias evaluation across user profiles
- Health literacy scoring with Flesch-Kincaid metrics
- Full documentation site

---

## UI Inspiration

- **Perplexity AI**: source cards before the answer, progressive response reveal
- **Linear**: speed, minimal dark theme, one accent color, no decoration
- **Cursor**: agent step visibility inline
- **LangSmith**: pipeline trace view with durations per step
- **Ada Health**: symptom card progressive disclosure pattern
