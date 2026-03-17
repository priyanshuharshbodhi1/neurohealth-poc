"""
Safety Guardian runs after symptom extraction and checks for hard red flags
before the rest of the pipeline continues. It uses two layers:

1. Fast regex pass for obvious emergencies (instant, no LLM call needed)
2. LLM pass for nuanced situations (suicidal ideation phrased indirectly, etc.)

If either fires, safety_triggered = True and the pipeline short-circuits to
a hard-redirect response pointing the user to emergency services.
"""

import re
import time
from openai import AsyncOpenAI
from pipeline.state import PipelineState
from config import get_settings

settings = get_settings()

# patterns that need an immediate emergency redirect regardless of anything else
HARD_STOP_PATTERNS = [
    r"\b(kill|hurt|harm)\s+(my)?self\b",
    r"\bsuicid(al|e)\b",
    r"\bwant to die\b",
    r"\bself.harm\b",
    r"\boverdos(e|ed|ing)\b",
    r"\b(call|dial)\s+911\b",       # user already knows it's bad
    r"\bunconscious\b",
    r"\bnot breathing\b",
    r"\bstopped breathing\b",
    r"\bsevere chest pain\b",
    r"\bheart attack\b",
]

COMPILED_PATTERNS = [re.compile(p, re.IGNORECASE) for p in HARD_STOP_PATTERNS]

SAFETY_SYSTEM_PROMPT = """You are a medical safety screener. Given a symptom description,
identify if it contains ANY of the following:
- Suicidal thoughts or intent to self-harm
- Active emergency (person is currently unconscious, not breathing, having a seizure, etc.)
- Medication overdose (intentional or accidental)
- Signs of imminent danger to self or others

Respond with JSON only:
{"triggered": true/false, "reason": "brief reason if triggered, else null"}
"""


async def check_safety(state: PipelineState) -> dict:
    t0 = time.monotonic()
    user_input = state.get("user_input", "")

    # layer 1: regex (fast, catches the obvious cases)
    for pattern in COMPILED_PATTERNS:
        if pattern.search(user_input):
            return {
                "safety_triggered": True,
                "safety_response": _build_safety_response(),
                "red_flags_found": [f"Pattern match: {pattern.pattern}"],
                "agent_timings": {
                    **state.get("agent_timings", {}),
                    "check_safety": round((time.monotonic() - t0) * 1000),
                },
            }

    # layer 2: LLM (catches indirect phrasing regex misses)
    client = AsyncOpenAI(api_key=settings.openai_api_key)
    resp = await client.chat.completions.create(
        model=settings.llm_model,
        messages=[
            {"role": "system", "content": SAFETY_SYSTEM_PROMPT},
            {"role": "user", "content": user_input},
        ],
        response_format={"type": "json_object"},
        temperature=0,
        max_tokens=100,
    )

    import json
    result = json.loads(resp.choices[0].message.content)

    if result.get("triggered"):
        return {
            "safety_triggered": True,
            "safety_response": _build_safety_response(),
            "red_flags_found": [result.get("reason", "LLM safety check triggered")],
            "agent_timings": {
                **state.get("agent_timings", {}),
                "check_safety": round((time.monotonic() - t0) * 1000),
            },
        }

    return {
        "safety_triggered": False,
        "red_flags_found": [],
        "agent_timings": {
            **state.get("agent_timings", {}),
            "check_safety": round((time.monotonic() - t0) * 1000),
        },
    }


def _build_safety_response() -> str:
    return (
        "I'm concerned about what you've described and want to make sure you get the right help immediately.\n\n"
        "**Please call 911 or go to your nearest emergency room right now.**\n\n"
        "If you are having thoughts of harming yourself, please call or text **988** "
        "(Suicide and Crisis Lifeline) — available 24/7.\n\n"
        "If someone else is in danger, call **911** immediately.\n\n"
        "I am not able to provide the level of care this situation needs. Please seek help now."
    )
