"""
Symptom Extractor agent.

Uses OpenAI structured outputs (beta.chat.completions.parse) so we get a
typed Pydantic model back instead of parsing JSON ourselves. This is more
reliable than prompting for JSON and hoping the format holds.
"""

import time
from openai import AsyncOpenAI
from pipeline.state import PipelineState
from models import ExtractedSymptoms
from config import get_settings

settings = get_settings()

SYSTEM_PROMPT = """You are a clinical intake specialist. Extract structured symptom
information from the patient's description. Be precise — only include information
explicitly stated or strongly implied. If a field is unknown, use "not specified".
For severity, infer from language: "a bit sore" = 3, "terrible pain" = 8-9, etc.
"""


async def extract_symptoms(state: PipelineState) -> dict:
    t0 = time.monotonic()
    client = AsyncOpenAI(api_key=settings.openai_api_key)

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    # include conversation history so follow-up messages get full context
    for msg in state.get("conversation_history", []):
        messages.append({"role": msg["role"], "content": msg["content"]})

    messages.append({"role": "user", "content": state["user_input"]})

    response = await client.beta.chat.completions.parse(
        model=settings.llm_model,
        messages=messages,
        response_format=ExtractedSymptoms,
        temperature=0,
    )

    extracted = response.choices[0].message.parsed

    return {
        "extracted_symptoms": extracted.model_dump(),
        "agent_timings": {
            **state.get("agent_timings", {}),
            "extract_symptoms": round((time.monotonic() - t0) * 1000),
        },
    }
