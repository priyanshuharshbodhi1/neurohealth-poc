export type LiteracyTier = "lay" | "semi" | "clinical"

export type UrgencyLevel =
  | "emergency"
  | "urgent_care"
  | "same_day"
  | "schedule"
  | "self_care"

export type AgentName =
  | "detect_literacy"
  | "extract_symptoms"
  | "check_safety"
  | "retrieve_hybrid"
  | "classify_urgency"
  | "generate_response"

export type AgentStatus = "pending" | "running" | "done" | "error" | "skipped"

export interface AgentStep {
  name: AgentName
  label: string
  status: AgentStatus
  duration_ms?: number
  output?: Record<string, unknown>
}

export interface ExtractedSymptoms {
  onset: string
  location: string
  severity: number
  duration: string
  character: string
  associated_symptoms: string[]
  aggravating_factors: string[]
  relieving_factors: string[]
  relevant_medications: string[]
  relevant_history: string[]
}

export interface UrgencyAssessment {
  level: UrgencyLevel
  esi_level: number
  reasoning: string
  red_flags: string[]
  recommended_action: string
}

export interface Source {
  title: string
  url: string
  score: number
}

export interface ClaimVerification {
  claim: string
  status: "verified" | "uncertain" | "unverified"
  source?: string | null
}

export interface KGNode {
  id: string
  label: string
  type: "symptom" | "disease" | "specialist"
}

export interface KGEdge {
  from: string
  to: string
  type: string
  weight: number
}

export interface KGSubgraph {
  nodes: KGNode[]
  edges: KGEdge[]
}

export interface RelatedDisease {
  disease_id: string
  label: string
  urgency: string
  score: number
  icd10: string
}

export interface PipelineResult {
  final_response: string
  urgency: UrgencyAssessment
  symptoms: ExtractedSymptoms
  sources: Source[]
  kg_subgraph?: KGSubgraph
  related_diseases?: RelatedDisease[]
  specialists?: Array<{ specialist_id: string; label: string; urgency_weight: number }>
  claim_verifications?: ClaimVerification[]
  confidence_score?: number
  literacy_tier: LiteracyTier
  safety_triggered: boolean
  safety_response?: string
}

export interface ChatMessage {
  id: string
  role: "user" | "assistant"
  content: string
  result?: PipelineResult
  isStreaming?: boolean
  timestamp: Date
}

// SSE event types coming from the backend
export type SSEEvent =
  | { type: "agent_start"; agent: AgentName; ts: number }
  | { type: "agent_complete"; agent: AgentName; output: Record<string, unknown>; duration_ms: number }
  | { type: "safety_triggered"; response: string; red_flags: string[] }
  | { type: "pipeline_complete"; [key: string]: unknown }
  | { type: "error"; message: string }
