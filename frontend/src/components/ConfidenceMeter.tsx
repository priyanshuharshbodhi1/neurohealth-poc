interface Props {
  score: number // 0-1
}

export default function ConfidenceMeter({ score }: Props) {
  const pct = Math.round(score * 100)
  const label = pct >= 75 ? "High" : pct >= 50 ? "Moderate" : "Low"
  const color =
    pct >= 75 ? "bg-emerald-500" : pct >= 50 ? "bg-yellow-500" : "bg-red-500"

  return (
    <div className="flex items-center gap-2">
      <span className="text-xs text-zinc-500">Confidence</span>
      <div className="h-1.5 w-20 overflow-hidden rounded-full bg-zinc-800">
        <div
          className={`h-full rounded-full transition-all duration-700 ${color}`}
          style={{ width: `${pct}%` }}
        />
      </div>
      <span className="text-xs text-zinc-500">
        {label} ({pct}%)
      </span>
    </div>
  )
}
