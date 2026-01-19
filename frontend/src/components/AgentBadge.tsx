"use client";

import type { Agent } from "@/store/slices/agentsSlice";

export function AgentBadge({ agent }: { agent: Agent | undefined }) {
  if (!agent) return null;

  return (
    <span className="inline-flex items-center gap-2 rounded-full border border-black/[.08] bg-white px-3 py-1 text-xs text-black dark:border-white/[.145] dark:bg-black dark:text-zinc-50">
      <span
        className="inline-block h-2.5 w-2.5 rounded-full"
        style={{ backgroundColor: agent.color }}
      />
      <span className="font-medium">{agent.name}</span>
    </span>
  );
}

