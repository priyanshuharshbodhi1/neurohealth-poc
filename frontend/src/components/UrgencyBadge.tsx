import type { UrgencyLevel } from "@/types"
import { AlertTriangle, Clock, Calendar, CalendarDays, Heart } from "lucide-react"

interface Props {
  level: UrgencyLevel
  esiLevel?: number
  action?: string
}

const CONFIG: Record<
  UrgencyLevel,
  { label: string; color: string; bg: string; border: string; Icon: React.ElementType }
> = {
  emergency: {
    label: "Emergency",
    color: "text-red-300",
    bg: "bg-red-950/60",
    border: "border-red-500/70",
    Icon: AlertTriangle,
  },
  urgent_care: {
    label: "Urgent Care",
    color: "text-orange-300",
    bg: "bg-orange-950/60",
    border: "border-orange-500/70",
    Icon: Clock,
  },
  same_day: {
    label: "See Doctor Today",
    color: "text-yellow-300",
    bg: "bg-yellow-950/40",
    border: "border-yellow-500/60",
    Icon: Clock,
  },
  schedule: {
    label: "Schedule Appointment",
    color: "text-blue-300",
    bg: "bg-blue-950/40",
    border: "border-blue-500/60",
    Icon: CalendarDays,
  },
  self_care: {
    label: "Self-Care",
    color: "text-emerald-300",
    bg: "bg-emerald-950/40",
    border: "border-emerald-500/60",
    Icon: Heart,
  },
}

export default function UrgencyBadge({ level, esiLevel, action }: Props) {
  const cfg = CONFIG[level]
  const { Icon } = cfg

  return (
    <div className={`flex items-start gap-3 rounded-lg border px-4 py-3 ${cfg.bg} ${cfg.border}`}>
      <Icon className={`mt-0.5 h-5 w-5 shrink-0 ${cfg.color}`} />
      <div className="min-w-0">
        <div className="flex items-center gap-2">
          <span className={`text-sm font-semibold ${cfg.color}`}>{cfg.label}</span>
          {esiLevel && (
            <span className="rounded bg-white/10 px-1.5 py-0.5 text-xs text-zinc-400">
              ESI {esiLevel}
            </span>
          )}
        </div>
        {action && (
          <p className="mt-0.5 text-xs text-zinc-400 leading-relaxed">{action}</p>
        )}
      </div>
    </div>
  )
}
