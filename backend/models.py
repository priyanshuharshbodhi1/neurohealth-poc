from pydantic import BaseModel, Field
from typing import Optional, Literal
from enum import Enum


class LiteracyTier(str, Enum):
    LAY = "lay"
    SEMI = "semi"
    CLINICAL = "clinical"


class UrgencyLevel(str, Enum):
    EMERGENCY = "emergency"
    URGENT_CARE = "urgent_care"
    SAME_DAY = "same_day"
    SCHEDULE = "schedule"
    SELF_CARE = "self_care"


# what the LLM returns from the symptom extraction step
class ExtractedSymptoms(BaseModel):
    onset: str = Field(description="When did this start? e.g. '2 hours ago', 'gradual over 3 days'")
    location: str = Field(description="Where in the body? e.g. 'chest, radiating to left arm'")
    severity: int = Field(ge=1, le=10, description="Pain/severity scale 1-10")
    duration: str = Field(description="How long has it been present?")
    character: str = Field(description="Quality of symptom, e.g. 'sharp', 'dull', 'burning'")
    associated_symptoms: list[str] = Field(default_factory=list)
    aggravating_factors: list[str] = Field(default_factory=list)
    relieving_factors: list[str] = Field(default_factory=list)
    relevant_medications: list[str] = Field(default_factory=list)
    relevant_history: list[str] = Field(default_factory=list)


class UrgencyAssessment(BaseModel):
    level: UrgencyLevel
    esi_level: int = Field(ge=1, le=5, description="Emergency Severity Index 1=most urgent, 5=least")
    reasoning: str
    red_flags: list[str] = Field(default_factory=list)
    recommended_action: str


class RetrievedDocument(BaseModel):
    doc_id: str
    title: str
    content: str
    url: str
    source: str = "MedlinePlus"
    bm25_score: float = 0.0
    vector_score: float = 0.0
    rrf_score: float = 0.0


class KGRelationship(BaseModel):
    from_node: str
    to_node: str
    relationship: str
    weight: float


class ClaimVerification(BaseModel):
    claim: str
    status: Literal["verified", "uncertain", "unverified"]
    source: Optional[str] = None


# API request/response shapes

class ConversationMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    message: str
    literacy_tier: LiteracyTier = LiteracyTier.LAY
    conversation_history: list[ConversationMessage] = Field(default_factory=list)


class RegenerateRequest(BaseModel):
    # regenerate the last response at a different literacy tier
    # the client sends the original symptom context so we skip re-running the pipeline
    extracted_symptoms: dict
    urgency_assessment: dict
    retrieved_documents: list[dict]
    kg_relationships: list[dict]
    literacy_tier: LiteracyTier


class HealthCheckResponse(BaseModel):
    status: str
    elasticsearch: str
    model: str
