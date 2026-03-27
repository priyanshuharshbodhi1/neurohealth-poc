# NeuroHealth PoC

NeuroHealth is a proof-of-concept multi-agent health assistant built for the UCSC OSPO NeuroHealth project. It combines a FastAPI backend, LangGraph pipeline orchestration, Elasticsearch hybrid retrieval, a small medical knowledge graph, and a Next.js frontend.

This repository currently demonstrates the core architecture and UI flow of the project. It is a demo-grade prototype, not a clinically validated system.

## What The Project Contains

### Backend

- `FastAPI` API server
- `LangGraph` multi-step pipeline
- OpenAI-based symptom extraction, triage, and response generation
- Safety screening agent
- Elasticsearch hybrid retrieval
- NetworkX medical knowledge graph
- MedlinePlus ingestion script

### Frontend

- `Next.js` app router frontend
- Live pipeline progress sidebar
- Chat interface
- Literacy mode toggle
- Urgency badge
- Symptom summary card
- Source cards
- Claim verification panel
- Confidence meter
- Safety banner

## Current Features

### 1. Multi-Agent Pipeline

The backend runs a sequential graph with these steps:

1. `detect_literacy`
2. `extract_symptoms`
3. `check_safety`
4. `retrieve_hybrid`
5. `classify_urgency`
6. `generate_response`

The frontend listens to SSE events and shows each step as pending, running, or done.

### 2. Structured Symptom Extraction

The symptom extractor uses OpenAI structured outputs to convert free-text input into a structured symptom object with:

- onset
- location
- severity
- duration
- character
- associated symptoms
- aggravating/relieving factors
- medication/history context

This is shown in the UI under the "What I understood" card.

### 3. Safety Screening

The safety guardian checks for severe or crisis-related language and can short-circuit the pipeline into an emergency response.

Current limitation:
- In the current graph order, safety runs after symptom extraction, so it still depends on the OpenAI call succeeding first.

### 4. Hybrid Retrieval

The retriever combines two sources:

- Elasticsearch search over MedlinePlus content
- Medical knowledge graph traversal over symptoms, diseases, and specialists

The Elasticsearch side is intended to use:

- BM25 text search
- dense vector search
- Reciprocal Rank Fusion (RRF)

The knowledge graph side provides:

- related disease hypotheses
- specialist suggestions
- a small subgraph for display/use in later stages

### 5. Urgency Classification

The urgency classifier maps symptoms into 5 levels:

- `emergency`
- `urgent_care`
- `same_day`
- `schedule`
- `self_care`

It also returns:

- ESI-style level
- reasoning
- red flags
- recommended action

### 6. Literacy-Adaptive Response Generation

Responses can be generated in three styles:

- `lay`
- `semi`
- `clinical`

The frontend lets the user switch tiers and regenerate the answer without rerunning the whole pipeline.

### 7. Claim Verification And Confidence

The response generator also:

- extracts checkable claims from the draft response
- compares them to retrieved document content
- marks claims as `verified`, `uncertain`, or `unverified`
- computes a simple confidence score

### 8. Streaming UI

The backend exposes an SSE endpoint. The frontend consumes these events and updates the UI in real time:

- agent start
- agent complete
- safety triggered
- pipeline complete

## Project Structure

```text
neurohealth-poc/
├── backend/
│   ├── agents/
│   ├── data/
│   ├── knowledge_graph/
│   ├── pipeline/
│   ├── search/
│   ├── main.py
│   ├── models.py
│   └── requirements.txt
├── frontend/
│   ├── src/app/
│   ├── src/components/
│   ├── src/hooks/
│   └── package.json
├── DEMO.md
├── Makefile
└── docker-compose.yml
```

## How To Run Locally

## Prerequisites

- Python 3.11+ or 3.12
- Node.js 20+
- npm
- Docker + Docker Compose
- OpenAI API key

## 1. Create Environment File

From `neurohealth-poc/`:

```bash
cp .env.example .env
```

Edit `.env` and put your real OpenAI API key:

```env
OPENAI_API_KEY=your_real_key
LLM_MODEL=gpt-4o-mini
EMBEDDING_MODEL=all-MiniLM-L6-v2
ELASTICSEARCH_URL=http://localhost:9200
ELASTICSEARCH_INDEX=medical_knowledge
ELASTICSEARCH_EMBEDDING_DIM=384
NEXT_PUBLIC_BACKEND_URL=http://localhost:8000
```

## 2. Start Elasticsearch

```bash
docker compose up -d elasticsearch kibana
```

## 3. Set Up Backend

```bash
cd backend
python3 -m venv .venv
.venv/bin/python -m pip install --index-url https://download.pytorch.org/whl/cpu torch
.venv/bin/python -m pip install -r requirements.txt aiohttp "elasticsearch==8.13.0"
```

Run the backend:

```bash
OPENAI_API_KEY=your_real_key \
LLM_MODEL=gpt-4o-mini \
EMBEDDING_MODEL=all-MiniLM-L6-v2 \
ELASTICSEARCH_URL=http://localhost:9200 \
ELASTICSEARCH_INDEX=medical_knowledge \
ELASTICSEARCH_EMBEDDING_DIM=384 \
.venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000
```

## 4. Set Up Frontend

In another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open:

- Frontend: `http://localhost:3000`
- Backend health: `http://localhost:8000/api/health`
- Kibana: `http://localhost:5601`

## 5. Ingest Data

Once backend and Elasticsearch are up:

```bash
curl -X POST http://localhost:8000/api/ingest
```

Check indexed document count:

```bash
curl http://localhost:9200/medical_knowledge/_count?pretty
```

## API Endpoints

- `POST /api/chat/stream`
- `POST /api/chat/regen`
- `GET /api/health`
- `POST /api/ingest`

## How The Main Features Work

### Chat Request Flow

1. User types symptoms in the frontend.
2. Frontend sends the request to `/api/chat/stream`.
3. Backend runs the LangGraph pipeline.
4. Each node emits SSE progress events.
5. Frontend updates the pipeline sidebar live.
6. Final response, urgency, symptoms, sources, and verification data are shown in the chat UI.

### Literacy Toggle Flow

1. User picks `Lay`, `Semi`, or `Clinical`.
2. Frontend stores the selected tier.
3. When regenerating, frontend calls `/api/chat/regen`.
4. Backend reruns only the response generation step using cached context.

### Retrieval Flow

1. Structured symptom data is converted into a search query.
2. Elasticsearch retrieves relevant MedlinePlus documents.
3. Knowledge graph traversal finds related diseases and specialist recommendations.
4. Both are passed into urgency classification and response generation.

### Safety Flow

1. The safety guardian scans the request.
2. If red flags are found, the pipeline stops.
3. The frontend shows an emergency banner instead of normal advice.

## Current Known Issues

These are important if you are demoing or describing the PoC honestly.

### 1. Docker Compose Is Not Fully Reliable Yet

The frontend Docker build expects `npm ci`, so a lockfile is required. A `package-lock.json` should be committed to keep Docker builds reproducible.

### 2. Backend Dependency Pinning Needs Tightening

The backend currently needs:

- `aiohttp`
- `elasticsearch==8.13.0`

Without this, the async Elasticsearch client can fail against the Elasticsearch 8.13 container.

### 3. Ingestion Source Needs Fixing

The current MedlinePlus ingestion URL in code returned `404` during testing:

- `https://medlineplus.gov/healthtopics.xml`

The official XML listing page is:

- `https://medlineplus.gov/xml.html`

The ingestion script should be updated to use the correct downloadable XML file URL from that listing.

### 4. Full Chat Requires A Real OpenAI API Key

Without a valid key:

- symptom extraction fails
- urgency classification fails
- response generation fails
- regeneration fails

### 5. Safety Is Not Yet Pre-LLM

Because `extract_symptoms` runs before `check_safety`, a valid OpenAI response is still required before the safety short-circuit can happen.

## Recommended Next Fixes

- Commit `package-lock.json`
- Pin backend Elasticsearch dependency to 8.x
- Add `aiohttp` to backend requirements
- Fix MedlinePlus ingestion source URL
- Move `check_safety` before `extract_symptoms` for true hard-stop behavior
- Add stronger error handling for failed SSE pipeline steps

## Notes

- This is a PoC for architecture and UX validation.
- It is not medical software and should not be presented as clinically validated.
- The strongest demo points are the pipeline visibility, hybrid retrieval design, triage framing, and literacy-adaptive response generation.
