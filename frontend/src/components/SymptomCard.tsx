"use client"

import { useState } from "react"
import type { ExtractedSymptoms } from "@/types"
import { ChevronDown, ChevronUp } from "lucide-react"

interface Props {
  symptoms: ExtractedSymptoms
}

function Row({ label, value }: { label: string; value: string | string[] | number }) {
  const display = Array.isArray(value) ? value.join(", ") || "None" : String(value)
  if (!display || display === "not specified" || display === "None") return null
  return (
    <div className="flex gap-3 py-1">
      <span className="w-36 shrink-0 text-xs text-zinc-500">{label}</span>
      <span className="text-xs text-zinc-300">{display}</span>
    </div>
  )
}

export default function SymptomCard({ symptoms }: Props) {
  const [open, setOpen] = useState(false)

  return (
    <div className="rounded-lg border border-zinc-800 bg-zinc-900/40 overflow-hidden">
      <button
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-center justify-between px-4 py-2.5 text-left hover:bg-zinc-800/40 transition-colors"
      >
        <div className="flex items-center gap-2">
          <span className="text-sm">🧬</span>
          <span className="text-xs font-medium text-zinc-300">What I understood</span>
          <span className="rounded bg-zinc-800 px-1.5 py-0.5 text-xs text-zinc-500">
            {symptoms.location}
          </span>
          {symptoms.severity > 0 && (
            <span className="rounded bg-zinc-800 px-1.5 py-0.5 text-xs text-zinc-500">
              {symptoms.severity}/10 severity
            </span>
          )}
        </div>
        {open ? (
          <ChevronUp className="h-4 w-4 text-zinc-600" />
        ) : (
          <ChevronDown className="h-4 w-4 text-zinc-600" />
        )}
      </button>

      {open && (
        <div className="border-t border-zinc-800 px-4 py-3">
          <Row label="Onset" value={symptoms.onset} />
          <Row label="Location" value={symptoms.location} />
          <Row label="Character" value={symptoms.character} />
          <Row label="Duration" value={symptoms.duration} />
          <Row label="Severity" value={`${symptoms.severity} / 10`} />
          <Row label="Associated" value={symptoms.associated_symptoms} />
          <Row label="Aggravated by" value={symptoms.aggravating_factors} />
          <Row label="Relieved by" value={symptoms.relieving_factors} />
          <Row label="Medications" value={symptoms.relevant_medications} />
          <Row label="Relevant history" value={symptoms.relevant_history} />
          <p className="mt-3 text-xs text-zinc-600">
            Extracted by Symptom Extractor agent. If anything is wrong, clarify in your next message.
          </p>
        </div>
      )}
    </div>
  )
}
