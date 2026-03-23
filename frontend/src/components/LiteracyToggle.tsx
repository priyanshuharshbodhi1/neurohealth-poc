"use client"

import type { LiteracyTier } from "@/types"
import clsx from "clsx"

interface Props {
  value: LiteracyTier
  onChange: (tier: LiteracyTier) => void
}

const TIERS: { value: LiteracyTier; label: string; desc: string }[] = [
  { value: "lay", label: "Lay", desc: "Plain English, no jargon" },
  { value: "semi", label: "Semi", desc: "Some medical terms explained" },
  { value: "clinical", label: "Clinical", desc: "Full clinical terminology" },
]

export default function LiteracyToggle({ value, onChange }: Props) {
  return (
    <div className="flex items-center gap-1 rounded-lg border border-zinc-800 bg-zinc-900/60 p-1">
      {TIERS.map((tier) => (
        <button
          key={tier.value}
          onClick={() => onChange(tier.value)}
          title={tier.desc}
          className={clsx(
            "rounded-md px-3 py-1.5 text-xs font-medium transition-all duration-150",
            value === tier.value
              ? "bg-teal-600 text-white shadow"
              : "text-zinc-500 hover:text-zinc-300"
          )}
        >
          {tier.label}
        </button>
      ))}
    </div>
  )
}
