from typing import TypedDict, Optional
from models import (
    LiteracyTier,
    UrgencyLevel,
    ExtractedSymptoms,
    UrgencyAssessment,
    RetrievedDocument,
    KGRelationship,
    ClaimVerification,
    ConversationMessage,
)


class PipelineState(TypedDict, total=False):
    # inputs
    user_input: str
    literacy_tier: LiteracyTier
    conversation_history: list[ConversationMessage]

    # agent outputs (populated as the graph runs)
    extracted_symptoms: Optional[dict]          # ExtractedSymptoms.model_dump()
    urgency_assessment: Optional[dict]          # UrgencyAssessment.model_dump()
    retrieved_documents: Optional[list[dict]]   # list[RetrievedDocument.model_dump()]
    kg_relationships: Optional[list[dict]]      # list of {from, to, type, weight}
    kg_subgraph: Optional[dict]                 # {nodes, edges} for the UI visualizer
    related_diseases: Optional[list[dict]]      # KG disease matches

    # response
    response_draft: Optional[str]
    final_response: Optional[str]
    claim_verifications: Optional[list[dict]]   # list[ClaimVerification.model_dump()]
    confidence_score: Optional[float]           # 0-1

    # safety
    safety_triggered: bool
    safety_response: Optional[str]
    red_flags_found: Optional[list[str]]

    # metadata
    agent_timings: dict  # agent_name -> elapsed_ms
