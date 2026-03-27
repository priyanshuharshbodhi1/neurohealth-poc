.PHONY: up down logs ingest backend frontend install-backend install-frontend

up:
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f

# Run just Elasticsearch locally (faster dev loop)
es:
	docker compose up -d elasticsearch

# Ingest MedlinePlus documents into Elasticsearch
ingest:
	cd backend && python -m data.ingest

# Local dev without Docker
backend:
	cd backend && uvicorn main:app --reload --port 8000

frontend:
	cd frontend && npm run dev

install-backend:
	cd backend && pip install -r requirements.txt

install-frontend:
	cd frontend && npm install

# Syntax check all Python files
check:
	cd backend && python -m py_compile main.py config.py models.py \
		search/es_client.py \
		knowledge_graph/medical_kg.py \
		pipeline/state.py pipeline/graph.py \
		agents/safety_guardian.py \
		agents/symptom_extractor.py \
		agents/urgency_classifier.py \
		agents/hybrid_retriever.py \
		agents/response_generator.py \
		data/ingest.py && echo "All syntax checks passed."
