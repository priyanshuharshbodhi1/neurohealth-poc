"use client"

import { useState } from "react"
import type { LiteracyTier } from "@/types"
import { useSSEChat } from "@/hooks/useSSEChat"
import ChatInterface from "@/components/ChatInterface"
import AgentPipeline from "@/components/AgentPipeline"
import LiteracyToggle from "@/components/LiteracyToggle"
import { Activity } from "lucide-react"

export default function Home() {
  const [tier, setTier] = useState<LiteracyTier>("lay")
  const { messages, agentSteps, isProcessing, sendMessage, regenerate, setLiteracy } =
    useSSEChat()

  function handleTierChange(t: LiteracyTier) {
    setTier(t)
    setLiteracy(t)
  }

  return (
    <div className="flex h-full flex-col bg-[#09090b]">
      {/* top bar */}
      <header className="flex items-center justify-between border-b border-zinc-800/60 bg-zinc-950/80 px-5 py-3 backdrop-blur">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-teal-600/20 ring-1 ring-teal-600/30">
            <Activity className="h-4 w-4 text-teal-400" />
          </div>
          <span className="font-semibold text-zinc-100 tracking-tight">NeuroHealth</span>
          <span className="hidden rounded bg-teal-950/60 px-2 py-0.5 text-[10px] font-medium text-teal-400 ring-1 ring-teal-700/40 sm:inline">
            GSoC PoC
          </span>
        </div>

        <LiteracyToggle value={tier} onChange={handleTierChange} />
      </header>

      {/* main layout: sidebar + chat */}
      <div className="flex min-h-0 flex-1">
        {/* left sidebar — agent pipeline */}
        <aside className="hidden w-64 shrink-0 border-r border-zinc-800/60 bg-zinc-950/40 p-4 md:flex md:flex-col">
          <AgentPipeline steps={agentSteps} isProcessing={isProcessing} />
        </aside>

        {/* center — chat */}
        <main className="flex min-w-0 flex-1 flex-col">
          <ChatInterface
            messages={messages}
            isProcessing={isProcessing}
            onSend={sendMessage}
            onRegenerate={regenerate}
            currentTier={tier}
          />
        </main>
      </div>
    </div>
  )
}
