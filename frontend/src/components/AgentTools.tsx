"use client";

import type { Agent } from "@/store/slices/agentsSlice";

const TOOL_DISPLAY_NAMES: Record<string, string> = {
  unit_converter: "Unit Converter",
  calculator: "Calculator",
  weather: "Weather",
};

function formatToolName(toolKey: string): string {
  return TOOL_DISPLAY_NAMES[toolKey] || toolKey;
}

export function AgentTools({ agent }: { agent: Agent | undefined }) {
  if (!agent) return null;

  const tools = agent.toolsEnabled || [];
  if (tools.length === 0) return null;

  return (
    <div className="mt-2 flex flex-wrap items-center gap-1.5">
      <span className="text-xs text-black/60 dark:text-white/60">Tools:</span>
      {tools.map((tool) => (
        <span
          key={tool}
          className="inline-flex items-center rounded-md border border-black/[.08] bg-zinc-50 px-2 py-0.5 text-xs text-black/80 dark:border-white/[.145] dark:bg-white/[.06] dark:text-white/80"
        >
          {formatToolName(tool)}
        </span>
      ))}
    </div>
  );
}
