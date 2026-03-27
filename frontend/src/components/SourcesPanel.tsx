import type { Source, ClaimVerification } from "@/types"
import { ExternalLink } from "lucide-react"

interface Props {
  sources: Source[]
  claims?: ClaimVerification[]
}

const CLAIM_COLORS = {
  verified: "border-emerald-500/40 text-emerald-400",
  uncertain: "border-yellow-500/40 text-yellow-400",
  unverified: "border-red-500/40 text-red-400",
}

const CLAIM_DOT = {
  verified: "bg-emerald-500",
  uncertain: "bg-yellow-500",
  unverified: "bg-red-500",
}

export default function SourcesPanel({ sources, claims }: Props) {
  if (!sources.length && !claims?.length) return null

  return (
    <div className="space-y-3">
      {/* Source cards — Perplexity style */}
      {sources.length > 0 && (
        <div>
          <p className="mb-2 text-xs font-medium uppercase tracking-widest text-zinc-500">
            Sources
          </p>
          <div className="flex flex-wrap gap-2">
            {sources.map((src, i) => (
              <a
                key={i}
                href={src.url}
                target="_blank"
                rel="noopener noreferrer"
                className="group flex max-w-[200px] items-center gap-2 rounded-lg border border-zinc-800 bg-zinc-900/60 px-3 py-2 text-xs transition-colors hover:border-zinc-600 hover:bg-zinc-800/80"
              >
                <div className="flex h-5 w-5 shrink-0 items-center justify-center rounded bg-blue-900/60 text-[10px] font-bold text-blue-300">
                  M
                </div>
                <span className="min-w-0 truncate text-zinc-300 group-hover:text-white">
                  {src.title}
                </span>
                <ExternalLink className="h-3 w-3 shrink-0 text-zinc-600 group-hover:text-zinc-400" />
              </a>
            ))}
          </div>
        </div>
      )}

      {/* Claim verification */}
      {claims && claims.length > 0 && (
        <div>
          <p className="mb-2 text-xs font-medium uppercase tracking-widest text-zinc-500">
            Claim Verification
          </p>
          <div className="space-y-1.5">
            {claims.map((c, i) => (
              <div
                key={i}
                className={`flex items-start gap-2 rounded border px-3 py-2 text-xs ${CLAIM_COLORS[c.status]}`}
              >
                <div
                  className={`mt-1 h-1.5 w-1.5 shrink-0 rounded-full ${CLAIM_DOT[c.status]}`}
                />
                <div className="min-w-0">
                  <span className="text-zinc-300">{c.claim}</span>
                  {c.source && (
                    <span className="ml-1 text-zinc-600">· {c.source}</span>
                  )}
                </div>
                <span className="ml-auto shrink-0 capitalize text-zinc-600">
                  {c.status}
                </span>
              </div>
            ))}
          </div>
          <p className="mt-1.5 text-xs text-zinc-600">
            Claims cross-checked against retrieved sources and medical knowledge graph
          </p>
        </div>
      )}
    </div>
  )
}
