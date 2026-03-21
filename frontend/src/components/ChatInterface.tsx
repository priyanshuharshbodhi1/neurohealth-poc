"use client"

import { useState, useRef, useEffect } from "react"
import type { ChatMessage, LiteracyTier } from "@/types"
import UrgencyBadge from "./UrgencyBadge"
import SourcesPanel from "./SourcesPanel"
import SymptomCard from "./SymptomCard"
import ConfidenceMeter from "./ConfidenceMeter"
import SafetyBanner from "./SafetyBanner"
import { Send, Loader2, RefreshCw, Bot, User } from "lucide-react"
import clsx from "clsx"

interface Props {
  messages: ChatMessage[]
  isProcessing: boolean
  onSend: (text: string, history: ChatMessage[]) => void
  onRegenerate: (messageId: string, tier: LiteracyTier) => void
  currentTier: LiteracyTier
}

const EXAMPLE_QUERIES = [
  "I have sharp chest pain that started an hour ago, radiating to my left arm. I'm sweating a lot.",
  "I've had a dull headache for 3 days that gets worse in the morning.",
  "I have a fever of 38.9°C, sore throat, and body aches since yesterday.",
]

export default function ChatInterface({
  messages,
  isProcessing,
  onSend,
  onRegenerate,
  currentTier,
}: Props) {
  const [input, setInput] = useState("")
  const bottomRef = useRef<HTMLDivElement>(null)
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages])

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (!input.trim() || isProcessing) return
    onSend(input.trim(), messages)
    setInput("")
    if (textareaRef.current) textareaRef.current.style.height = "auto"
  }

  function handleKeyDown(e: React.KeyboardEvent) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault()
      handleSubmit(e as unknown as React.FormEvent)
    }
  }

  function autoResize(e: React.ChangeEvent<HTMLTextAreaElement>) {
    setInput(e.target.value)
    e.target.style.height = "auto"
    e.target.style.height = `${Math.min(e.target.scrollHeight, 160)}px`
  }

  const isEmpty = messages.length === 0

  return (
    <div className="flex h-full flex-col">
      {/* message list */}
      <div className="flex-1 overflow-y-auto px-4 py-6">
        {isEmpty ? (
          <Welcome onExample={(q) => { setInput(q) }} />
        ) : (
          <div className="mx-auto max-w-2xl space-y-6">
            {messages.map((msg) => (
              <MessageRow
                key={msg.id}
                message={msg}
                onRegenerate={onRegenerate}
                currentTier={currentTier}
              />
            ))}
            <div ref={bottomRef} />
          </div>
        )}
      </div>

      {/* input bar */}
      <div className="border-t border-zinc-800 bg-zinc-950 px-4 py-4">
        <form onSubmit={handleSubmit} className="mx-auto max-w-2xl">
          <div className="flex items-end gap-3 rounded-xl border border-zinc-700 bg-zinc-900 px-4 py-3 focus-within:border-teal-600/60 transition-colors">
            <textarea
              ref={textareaRef}
              rows={1}
              value={input}
              onChange={autoResize}
              onKeyDown={handleKeyDown}
              placeholder="Describe your symptoms..."
              disabled={isProcessing}
              className="flex-1 resize-none bg-transparent text-sm text-zinc-200 placeholder-zinc-600 outline-none"
            />
            <button
              type="submit"
              disabled={!input.trim() || isProcessing}
              className={clsx(
                "flex h-8 w-8 shrink-0 items-center justify-center rounded-lg transition-colors",
                input.trim() && !isProcessing
                  ? "bg-teal-600 text-white hover:bg-teal-500"
                  : "cursor-not-allowed bg-zinc-800 text-zinc-600"
              )}
            >
              {isProcessing ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Send className="h-4 w-4" />
              )}
            </button>
          </div>
          <p className="mt-2 text-center text-xs text-zinc-700">
            Not a substitute for professional medical advice. Always consult a healthcare provider.
          </p>
        </form>
      </div>
    </div>
  )
}

function Welcome({ onExample }: { onExample: (q: string) => void }) {
  return (
    <div className="flex h-full flex-col items-center justify-center gap-8 px-4">
      <div className="text-center">
        <div className="mb-3 flex justify-center">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-teal-600/20 ring-1 ring-teal-600/30">
            <span className="text-2xl">🧠</span>
          </div>
        </div>
        <h1 className="text-2xl font-semibold text-zinc-100">NeuroHealth</h1>
        <p className="mt-2 text-sm text-zinc-500">
          Describe your symptoms and get evidence-based guidance with urgency assessment
        </p>
      </div>

      <div className="w-full max-w-lg space-y-2">
        <p className="text-xs font-medium uppercase tracking-wider text-zinc-600">Try an example</p>
        {EXAMPLE_QUERIES.map((q, i) => (
          <button
            key={i}
            onClick={() => onExample(q)}
            className="w-full rounded-lg border border-zinc-800 bg-zinc-900/50 px-4 py-3 text-left text-sm text-zinc-400 transition-colors hover:border-zinc-700 hover:bg-zinc-800/60 hover:text-zinc-200"
          >
            {q}
          </button>
        ))}
      </div>
    </div>
  )
}

function MessageRow({
  message,
  onRegenerate,
  currentTier,
}: {
  message: ChatMessage
  onRegenerate: (id: string, tier: LiteracyTier) => void
  currentTier: LiteracyTier
}) {
  const { role, content, result, isStreaming } = message

  if (role === "user") {
    return (
      <div className="flex justify-end">
        <div className="flex max-w-[80%] items-start gap-2">
          <div className="rounded-2xl rounded-tr-sm bg-teal-700/30 px-4 py-3 text-sm text-zinc-200 ring-1 ring-teal-600/20">
            {content}
          </div>
          <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-teal-700/30 ring-1 ring-teal-600/20">
            <User className="h-3.5 w-3.5 text-teal-300" />
          </div>
        </div>
      </div>
    )
  }

  // assistant message
  return (
    <div className="flex items-start gap-3">
      <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-zinc-800">
        <Bot className="h-3.5 w-3.5 text-teal-400" />
      </div>

      <div className="min-w-0 flex-1 space-y-3">
        {/* urgency badge appears as soon as urgency_assessment is available */}
        {result?.urgency && !result.safety_triggered && (
          <UrgencyBadge
            level={result.urgency.level}
            esiLevel={result.urgency.esi_level}
            action={result.urgency.recommended_action}
          />
        )}

        {/* source cards — Perplexity style, appear before full response */}
        {result?.sources && result.sources.length > 0 && !isStreaming && (
          <div className="flex flex-wrap gap-2">
            {result.sources.slice(0, 4).map((src, i) => (
              <a
                key={i}
                href={src.url}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-1.5 rounded-full border border-zinc-800 bg-zinc-900/60 px-2.5 py-1 text-xs text-zinc-400 hover:border-zinc-600 hover:text-zinc-200 transition-colors"
              >
                <span className="text-[10px] font-bold text-blue-400">M</span>
                <span className="max-w-[120px] truncate">{src.title}</span>
                <span className="text-zinc-600">{i + 1}</span>
              </a>
            ))}
          </div>
        )}

        {/* safety override */}
        {result?.safety_triggered && result.safety_response && (
          <SafetyBanner response={result.safety_response} />
        )}

        {/* main response text */}
        {!result?.safety_triggered && (
          <div className="text-sm leading-relaxed text-zinc-300">
            {content || (isStreaming && <span className="inline-block h-4 w-0.5 animate-pulse bg-teal-400 align-middle" />)}
          </div>
        )}

        {/* bottom details — only when fully loaded */}
        {!isStreaming && result && !result.safety_triggered && (
          <div className="space-y-3 pt-1">
            {result.symptoms && <SymptomCard symptoms={result.symptoms} />}

            <SourcesPanel
              sources={result.sources ?? []}
              claims={result.claim_verifications}
            />

            <div className="flex items-center justify-between">
              {result.confidence_score != null && (
                <ConfidenceMeter score={result.confidence_score} />
              )}
              <button
                onClick={() => onRegenerate(message.id, currentTier)}
                title="Regenerate at current literacy level"
                className="flex items-center gap-1 text-xs text-zinc-600 hover:text-zinc-400 transition-colors"
              >
                <RefreshCw className="h-3.5 w-3.5" />
                Regen
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
