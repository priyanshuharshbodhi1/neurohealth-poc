import { AlertOctagon, Phone } from "lucide-react"

interface Props {
  response: string
}

export default function SafetyBanner({ response }: Props) {
  return (
    <div className="rounded-xl border-2 border-red-500/60 bg-red-950/40 p-5">
      <div className="mb-3 flex items-center gap-2">
        <AlertOctagon className="h-5 w-5 text-red-400" />
        <span className="font-semibold text-red-300">Immediate Action Required</span>
      </div>
      <div className="prose-sm text-zinc-200 whitespace-pre-wrap leading-relaxed text-sm">
        {response}
      </div>
      <div className="mt-4 flex flex-wrap gap-3">
        <a
          href="tel:911"
          className="flex items-center gap-2 rounded-lg bg-red-600 px-4 py-2 text-sm font-medium text-white hover:bg-red-500 transition-colors"
        >
          <Phone className="h-4 w-4" />
          Call 911
        </a>
        <a
          href="tel:988"
          className="flex items-center gap-2 rounded-lg border border-red-500/50 bg-red-900/40 px-4 py-2 text-sm font-medium text-red-200 hover:bg-red-900/60 transition-colors"
        >
          <Phone className="h-4 w-4" />
          Crisis Line: 988
        </a>
      </div>
    </div>
  )
}
