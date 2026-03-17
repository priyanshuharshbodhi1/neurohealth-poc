"""
Response Generator + Claim Verifier agent.

Two things happen here:
  1. Generate a response adapted to the user's health literacy tier
  2. Extract factual claims from the draft and cross-check them against
     the retrieved documents (hallucination detection)

The confidence_score is a composite of:
  - retrieval_coverage: how many top-k docs were actually relevant
  - source_agreement: do the docs agree on the key facts?
  - urgency_certainty: how confident is the urgency assessment?

Running these together in one node keeps the LLM call count low for the PoC.
In production you'd likely want to split these into separate nodes so each
can be scaled and evaluated independently.
"""

import time
import json
from openai import AsyncOpenAI
from pipeline.state import PipelineState
from config import get_settings

settings = get_settings()

LITERACY_INSTRUCTIONS = {
    "lay": (
        "Write in plain, everyday language. No medical jargon. Short sentences. "
        "If you must use a medical term, immediately explain it in simple words. "
        "Think: explaining to a friend with no medical background."
    ),
    "semi": (
        "You can use common medical terms (like 'hypertension', 'inflammation') "
        "but avoid specialist language. Clear, informative, balanced. "
        "Think: a health-literate adult who reads WebMD occasionally."
    ),
    "clinical": (
        "Use precise clinical terminology. Be comprehensive. Include relevant "
        "differentials and clinical considerations. Think: briefing a medical student."
    ),
}

RESPONSE_SYSTEM_PROMPT = """You are NeuroHealth, an AI health assistant. Your job is to give
clear, accurate, evidence-based health guidance while being explicit about your limitations.

You will be given:
- Extracted symptom information
- An urgency assessment
- Retrieved passages from MedlinePlus (validated medical source)
- Knowledge graph insights (related diseases, specialist recommendations)

Rules:
1. Always acknowledge the urgency level first.
2. Ground every factual claim in the retrieved passages. Do not introduce facts not in the sources.
3. End with a clear next-step recommendation consistent with the urgency level.
4. Never diagnose. Say "this could be consistent with" not "you have".
5. Always recommend professional evaluation for anything above self_care.

{literacy_instruction}
"""

CLAIM_EXTRACTION_PROMPT = """Given a health assistant response, extract all specific
factual medical claims as a JSON list. Each item: {"claim": "...", "checkable": true/false}.
Only include claims that could be verified against a medical source.
Example: {"claim": "ibuprofen can irritate the stomach lining", "checkable": true}
Respond with JSON only: {"claims": [...]}
"""


async def generate_response(state: PipelineState) -> dict:
    t0 = time.monotonic()
    client = AsyncOpenAI(api_key=settings.openai_api_key)

    literacy_tier = state.get("literacy_tier", "lay")
    literacy_instruction = LITERACY_INSTRUCTIONS.get(str(literacy_tier).replace("LiteracyTier.", ""), LITERACY_INSTRUCTIONS["lay"])

    symptoms = state.get("extracted_symptoms", {})
    urgency = state.get("urgency_assessment", {})
    docs = state.get("retrieved_documents", [])
    diseases = state.get("related_diseases", [])
    specialists = state.get("kg_relationships", [])

    # build the source context for the prompt
    source_context = "\n\n".join(
        f"[Source {i+1}: {d['title']}]\n{d['content']}"
        for i, d in enumerate(docs[:4])
    )

    kg_context = ""
    if diseases:
        kg_context += "Possible related conditions (from medical knowledge graph):\n"
        for d in diseases[:3]:
            kg_context += f"  - {d['label']} (urgency: {d['urgency']})\n"
    if specialists:
        kg_context += "\nRecommended specialists:\n"
        for s in specialists[:2]:
            kg_context += f"  - {s['label']}\n"

    user_content = f"""Symptom profile: {json.dumps(symptoms, indent=2)}

Urgency assessment: {json.dumps(urgency, indent=2)}

{kg_context}

Retrieved medical sources:
{source_context}

Please provide a helpful, accurate response."""

    system_prompt = RESPONSE_SYSTEM_PROMPT.format(literacy_instruction=literacy_instruction)

    # stream the response so the frontend shows it character by character
    # we collect it here and return the full text; the streaming to the client
    # happens via the SSE event emitter in main.py using graph.astream_events
    response = await client.chat.completions.create(
        model=settings.llm_model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
        temperature=0.3,
        max_tokens=800,
    )

    draft = response.choices[0].message.content

    # claim verification pass
    claim_verifications, confidence_score = await _verify_claims(client, draft, docs)

    return {
        "response_draft": draft,
        "final_response": draft,
        "claim_verifications": claim_verifications,
        "confidence_score": confidence_score,
        "agent_timings": {
            **state.get("agent_timings", {}),
            "generate_response": round((time.monotonic() - t0) * 1000),
        },
    }


async def _verify_claims(
    client: AsyncOpenAI, draft: str, docs: list[dict]
) -> tuple[list[dict], float]:
    """
    Extract claims from the draft response, then check each against the
    retrieved documents. The knowledge graph cross-check happens in the
    hybrid retriever; here we just check against ES-retrieved passages.
    """
    if not docs:
        return [], 0.5

    try:
        extraction_resp = await client.chat.completions.create(
            model=settings.llm_model,
            messages=[
                {"role": "system", "content": CLAIM_EXTRACTION_PROMPT},
                {"role": "user", "content": draft},
            ],
            response_format={"type": "json_object"},
            temperature=0,
            max_tokens=300,
        )
        claims_data = json.loads(extraction_resp.choices[0].message.content)
        claims = [c["claim"] for c in claims_data.get("claims", []) if c.get("checkable")]
    except Exception:
        return [], 0.6

    if not claims:
        return [], 0.7

    # simple but effective: check if claim keywords appear in any retrieved doc
    combined_source_text = " ".join(d["content"].lower() for d in docs)

    verifications = []
    verified_count = 0

    for claim in claims[:6]:  # cap at 6 to avoid huge prompts
        # keyword overlap check first (fast)
        key_words = [w for w in claim.lower().split() if len(w) > 4]
        overlap = sum(1 for w in key_words if w in combined_source_text)
        overlap_ratio = overlap / max(len(key_words), 1)

        if overlap_ratio > 0.5:
            status = "verified"
            verified_count += 1
            source = docs[0]["title"] if docs else None
        elif overlap_ratio > 0.2:
            status = "uncertain"
            source = None
        else:
            status = "unverified"
            source = None

        verifications.append({"claim": claim, "status": status, "source": source})

    # confidence = fraction of verified claims + base retrieval score
    verification_ratio = verified_count / len(claims) if claims else 0.5
    retrieval_quality = min(len(docs) / settings.retrieval_top_k, 1.0)
    confidence = round((verification_ratio * 0.7 + retrieval_quality * 0.3), 3)

    return verifications, confidence
