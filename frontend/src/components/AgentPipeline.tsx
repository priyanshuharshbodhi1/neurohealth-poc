"use client"

import type { AgentStep } from "@/types"
import { CheckCircle2, Circle, Loader2, XCircle, ShieldCheck } from "lucide-react"

interface Props {
  steps: AgentStep[]
  isProcessing: boolean
}

const ICONS: Record<string, string> = {
  detect_literacy: "🔍",
  extract_symptoms: "🧬",
  check_safety: "🛡️",
  retrieve_hybrid: "📚",
  classify_urgency: "⚡",
  generate_response: "✍️",
}

export default function AgentPipeline({ steps, isProcessing }: Props) {
  return (
    <div className="flex flex-col gap-1">
      <div className="mb-3 flex items-center justify-between">
        <span className="text-xs font-medium uppercase tracking-widest text-zinc-500">
          Pipeline
        </span>
        {isProcessing && (
          <span className="flex items-center gap-1 text-xs text-teal-400">
            <Loader2 className="h-3 w-3 animate-spin" />
            Running
          </span>
        )}
      </div>

      {steps.map((step, i) => (
        <div key={step.name} className="relative">
          {/* connector line between steps */}
          {i < steps.length - 1 && (
            <div
              className={`absolute left-4 top-8 h-full w-px transition-colors duration-500 ${
                step.status === "done" ? "bg-teal-600/50" : "bg-zinc-800"
              }`}
            />
          )}

          <div
            className={`relative flex items-center gap-3 rounded-lg px-3 py-2.5 transition-all duration-300 ${
              step.status === "running"
                ? "bg-teal-950/50 ring-1 ring-teal-700/50"
                : step.status === "done"
                ? "bg-zinc-900/50"
                : step.status === "error"
                ? "bg-red-950/40 ring-1 ring-red-800/50"
                : "opacity-40"
            }`}
          >
            {/* status icon */}
            <div className="shrink-0">
              {step.status === "running" && (
                <Loader2 className="h-4 w-4 animate-spin text-teal-400" />
              )}
              {step.status === "done" && (
                <CheckCircle2 className="h-4 w-4 text-teal-500" />
              )}
              {step.status === "error" && (
                <XCircle className="h-4 w-4 text-red-400" />
              )}
              {step.status === "pending" && (
                <Circle className="h-4 w-4 text-zinc-700" />
              )}
              {step.status === "skipped" && (
                <Circle className="h-4 w-4 text-zinc-600" />
              )}
            </div>

            {/* agent emoji + label */}
            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-1.5">
                <span className="text-sm">{ICONS[step.name] ?? "•"}</span>
                <span
                  className={`truncate text-sm ${
                    step.status === "running"
                      ? "text-teal-200 font-medium"
                      : step.status === "done"
                      ? "text-zinc-300"
                      : step.status === "error"
                      ? "text-red-300"
                      : "text-zinc-600"
                  }`}
                >
                  {step.label}
                </span>
              </div>

              {/* inline output summary for retriever and verifier */}
              {step.status === "done" && step.output && (
                <StepOutputSummary name={step.name} output={step.output} />
              )}
            </div>

            {/* duration badge */}
            {step.status === "done" && step.duration_ms !== undefined && (
              <span className="shrink-0 text-xs text-zinc-600">
                {step.duration_ms < 1000
                  ? `${step.duration_ms}ms`
                  : `${(step.duration_ms / 1000).toFixed(1)}s`}
              </span>
            )}
          </div>
        </div>
      ))}

      {/* Safety Guardian is always monitoring — shown separately at the bottom */}
      <div className="mt-3 flex items-center gap-2 rounded-lg border border-zinc-800 bg-zinc-900/30 px-3 py-2">
        <ShieldCheck className="h-4 w-4 text-zinc-600" />
        <span className="text-xs text-zinc-600">Safety Guardian — always active</span>
        <div
          className={`ml-auto h-1.5 w-1.5 rounded-full ${
            isProcessing ? "animate-pulse bg-teal-500" : "bg-zinc-700"
          }`}
        />
      </div>
    </div>
  )
}

function StepOutputSummary({
  name,
  output,
}: {
  name: string
  output: Record<string, unknown>
}) {
  if (name === "retrieve_hybrid") {
    return (
      <p className="mt-0.5 text-xs text-zinc-500">
        {String(output.doc_count ?? 0)} docs, {String(output.disease_count ?? 0)} KG matches
      </p>
    )
  }
  if (name === "generate_response") {
    const conf = output.confidence_score as number | undefined
    const claimCount = output.claim_count as number | undefined
    return (
      <p className="mt-0.5 text-xs text-zinc-500">
        {claimCount ?? 0} claims verified
        {conf != null ? ` · ${Math.round(conf * 100)}% confidence` : ""}
      </p>
    )
  }
  if (name === "classify_urgency") {
    const ua = output as { level?: string }
    return ua.level ? (
      <p className="mt-0.5 text-xs text-zinc-500 capitalize">{ua.level.replace("_", " ")}</p>
    ) : null
  }
  if (name === "extract_symptoms") {
    const s = output as { location?: string; severity?: number }
    return s.location ? (
      <p className="mt-0.5 text-xs text-zinc-500">
        {s.location}{s.severity != null ? `, severity ${s.severity}/10` : ""}
      </p>
    ) : null
  }
  return null
}
