"use client"

import { useState, useCallback, useRef } from "react"
import type {
  ChatMessage,
  AgentStep,
  AgentName,
  LiteracyTier,
  PipelineResult,
  SSEEvent,
} from "@/types"

const BACKEND_URL = process.env.NEXT_PUBLIC_BACKEND_URL ?? "http://localhost:8000"

const AGENT_LABELS: Record<AgentName, string> = {
  detect_literacy: "Literacy Detector",
  extract_symptoms: "Symptom Extractor",
  check_safety: "Safety Guardian",
  retrieve_hybrid: "Hybrid Retriever",
  classify_urgency: "Urgency Classifier",
  generate_response: "Response Generator",
}

const AGENT_ORDER: AgentName[] = [
  "detect_literacy",
  "extract_symptoms",
  "check_safety",
  "retrieve_hybrid",
  "classify_urgency",
  "generate_response",
]

function buildInitialSteps(): AgentStep[] {
  return AGENT_ORDER.map((name) => ({
    name,
    label: AGENT_LABELS[name],
    status: "pending",
  }))
}

function uid() {
  return Math.random().toString(36).slice(2, 10)
}

export function useSSEChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [agentSteps, setAgentSteps] = useState<AgentStep[]>(buildInitialSteps())
  const [isProcessing, setIsProcessing] = useState(false)
  const [activeMessageId, setActiveMessageId] = useState<string | null>(null)

  // keep a ref so the event handler closure always sees the latest value
  const literacyRef = useRef<LiteracyTier>("lay")

  const setLiteracy = useCallback((tier: LiteracyTier) => {
    literacyRef.current = tier
  }, [])

  const updateAgentStep = useCallback(
    (name: AgentName, patch: Partial<AgentStep>) => {
      setAgentSteps((prev) =>
        prev.map((s) => (s.name === name ? { ...s, ...patch } : s))
      )
    },
    []
  )

  const sendMessage = useCallback(
    async (text: string, history: ChatMessage[]) => {
      if (!text.trim() || isProcessing) return

      const userMsg: ChatMessage = {
        id: uid(),
        role: "user",
        content: text,
        timestamp: new Date(),
      }

      const assistantId = uid()
      const assistantMsg: ChatMessage = {
        id: assistantId,
        role: "assistant",
        content: "",
        isStreaming: true,
        timestamp: new Date(),
      }

      setMessages((prev) => [...prev, userMsg, assistantMsg])
      setActiveMessageId(assistantId)
      setIsProcessing(true)
      setAgentSteps(buildInitialSteps())

      const conversationHistory = history
        .filter((m) => !m.isStreaming)
        .map((m) => ({ role: m.role, content: m.content }))

      try {
        const response = await fetch(`${BACKEND_URL}/api/chat/stream`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            message: text,
            literacy_tier: literacyRef.current,
            conversation_history: conversationHistory,
          }),
        })

        if (!response.ok) throw new Error(`Backend error ${response.status}`)
        if (!response.body) throw new Error("No response body")

        const reader = response.body.getReader()
        const decoder = new TextDecoder()
        let buffer = ""

        while (true) {
          const { done, value } = await reader.read()
          if (done) break

          buffer += decoder.decode(value, { stream: true })
          const lines = buffer.split("\n")
          buffer = lines.pop() ?? ""

          for (const line of lines) {
            if (!line.startsWith("data: ")) continue
            const raw = line.slice(6).trim()
            if (raw === "[DONE]") break

            let event: SSEEvent
            try {
              event = JSON.parse(raw)
            } catch {
              continue
            }

            handleSSEEvent(event, assistantId, updateAgentStep, setMessages)
          }
        }
      } catch (err) {
        console.error("SSE error:", err)
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantId
              ? {
                  ...m,
                  content: "Something went wrong. Please check that the backend is running.",
                  isStreaming: false,
                }
              : m
          )
        )
      } finally {
        setIsProcessing(false)
        setActiveMessageId(null)
      }
    },
    [isProcessing, updateAgentStep]
  )

  const regenerate = useCallback(
    async (messageId: string, newTier: LiteracyTier) => {
      const msg = messages.find((m) => m.id === messageId)
      if (!msg?.result) return

      try {
        const resp = await fetch(`${BACKEND_URL}/api/chat/regen`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            extracted_symptoms: msg.result.symptoms,
            urgency_assessment: msg.result.urgency,
            retrieved_documents: msg.result.sources.map((s) => ({
              doc_id: "",
              title: s.title,
              content: "",
              url: s.url,
              rrf_score: s.score,
            })),
            kg_relationships: msg.result.specialists ?? [],
            literacy_tier: newTier,
          }),
        })

        const data = await resp.json()

        setMessages((prev) =>
          prev.map((m) =>
            m.id === messageId
              ? {
                  ...m,
                  content: data.final_response,
                  result: {
                    ...m.result!,
                    final_response: data.final_response,
                    claim_verifications: data.claim_verifications,
                    confidence_score: data.confidence_score,
                    literacy_tier: newTier,
                  },
                }
              : m
          )
        )
      } catch (err) {
        console.error("Regenerate error:", err)
      }
    },
    [messages]
  )

  return {
    messages,
    agentSteps,
    isProcessing,
    activeMessageId,
    sendMessage,
    regenerate,
    setLiteracy,
  }
}

function handleSSEEvent(
  event: SSEEvent,
  assistantId: string,
  updateAgentStep: (name: AgentName, patch: Partial<AgentStep>) => void,
  setMessages: React.Dispatch<React.SetStateAction<ChatMessage[]>>
) {
  switch (event.type) {
    case "agent_start":
      updateAgentStep(event.agent, { status: "running" })
      break

    case "agent_complete":
      updateAgentStep(event.agent, {
        status: "done",
        duration_ms: event.duration_ms,
        output: event.output,
      })
      break

    case "safety_triggered":
      updateAgentStep("check_safety", { status: "error" })
      setMessages((prev) =>
        prev.map((m) =>
          m.id === assistantId
            ? {
                ...m,
                content: event.response,
                isStreaming: false,
                result: {
                  final_response: event.response,
                  safety_triggered: true,
                  safety_response: event.response,
                } as PipelineResult,
              }
            : m
        )
      )
      break

    case "pipeline_complete": {
      const result = event as unknown as PipelineResult & { type: string }
      setMessages((prev) =>
        prev.map((m) =>
          m.id === assistantId
            ? {
                ...m,
                content: result.final_response,
                isStreaming: false,
                result: {
                  final_response: result.final_response,
                  urgency: result.urgency,
                  symptoms: result.symptoms,
                  sources: result.sources,
                  kg_subgraph: result.kg_subgraph,
                  related_diseases: result.related_diseases,
                  specialists: result.specialists,
                  claim_verifications: result.claim_verifications,
                  confidence_score: result.confidence_score,
                  literacy_tier: result.literacy_tier as LiteracyTier,
                  safety_triggered: false,
                },
              }
            : m
        )
      )
      break
    }
  }
}
