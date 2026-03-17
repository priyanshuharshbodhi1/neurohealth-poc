"""
Urgency Classifier agent.

Outputs one of five urgency tiers grounded in the Emergency Severity Index (ESI)
protocol, which is the most widely used ED triage system in the US.

ESI 1 (Resuscitation)  -> emergency
ESI 2 (Emergent)       -> emergency
ESI 3 (Urgent)         -> urgent_care or same_day
ESI 4 (Less urgent)    -> schedule
ESI 5 (Non-urgent)     -> self_care

The LLM reasons over both the extracted symptom struct and the knowledge graph's
disease hypotheses (injected via context), which is why this runs after both
the symptom extractor AND the KG query.
"""

import time
from openai import AsyncOpenAI
from pipeline.state import PipelineState
from models import UrgencyAssessment
from config import get_settings

settings = get_settings()

SYSTEM_PROMPT = """You are an emergency triage nurse using the Emergency Severity Index (ESI).

ESI levels:
  1 (Resuscitation): Immediate life threat — airway/breathing/circulation unstable
  2 (Emergent): High-risk, severe pain/distress, vital sign abnormality likely
  3 (Urgent): Requires multiple resources, stable vitals — hours to be seen safely
  4 (Less urgent): One intervention needed — could wait several hours
  5 (Non-urgent): No resources needed — minor, self-limiting

Map ESI to urgency_level:
  ESI 1-2 -> "emergency"
  ESI 3   -> "urgent_care" (if acute) or "same_day" (if subacute)
  ESI 4   -> "schedule"
  ESI 5   -> "self_care"

Always list specific red flags that raised or lowered urgency. Be conservative —
if uncertain between two levels, pick the more urgent one.
"""


async def classify_urgency(state: PipelineState) -> dict:
    t0 = time.monotonic()
    client = AsyncOpenAI(api_key=settings.openai_api_key)

    symptoms = state.get("extracted_symptoms", {})
    related_diseases = state.get("related_diseases", [])

    # Give the classifier the KG-derived hypotheses as additional context.
    # This matters: a user who mentions "chest pain + sweating + jaw pain"
    # gets MI flagged by the KG, which the classifier should weigh heavily.
    disease_context = ""
    if related_diseases:
        top = related_diseases[:3]
        disease_context = "\n\nKnowledge graph disease hypotheses (by symptom match score):\n"
        for d in top:
            disease_context += f"  - {d['label']} (urgency: {d['urgency']}, score: {d['score']})\n"

    user_content = f"Symptom profile:\n{symptoms}{disease_context}"

    response = await client.beta.chat.completions.parse(
        model=settings.llm_model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
        response_format=UrgencyAssessment,
        temperature=0,
    )

    assessment = response.choices[0].message.parsed

    return {
        "urgency_assessment": assessment.model_dump(),
        "agent_timings": {
            **state.get("agent_timings", {}),
            "classify_urgency": round((time.monotonic() - t0) * 1000),
        },
    }
