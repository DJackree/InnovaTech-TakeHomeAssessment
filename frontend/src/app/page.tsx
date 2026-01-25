"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { fetchAgents } from "@/store/slices/agentsSlice";
import {
  createConversation,
  deleteConversation,
  fetchConversations,
} from "@/store/slices/conversationsSlice";
import { useAppDispatch, useAppSelector } from "@/store/hooks";
import { AgentTools } from "@/components/AgentTools";

export default function Home() {
  const dispatch = useAppDispatch();
  const agentsState = useAppSelector((s) => s.agents);
  const { agents } = agentsState;
  const { conversations } = useAppSelector((s) => s.conversations);
  const [selectedAgent, setSelectedAgent] = useState<string>("");

  const agentByKey = new Map(agents.map((a) => [a.key, a]));

  useEffect(() => {
    dispatch(fetchAgents());
    dispatch(fetchConversations());
  }, [dispatch]);

  // When agents load, ensure a valid selection.
  useEffect(() => {
    if (agents.length === 0) return;
    if (!selectedAgent || !agents.some((a) => a.key === selectedAgent)) {
      setSelectedAgent(agents[0].key);
    }
  }, [agents, selectedAgent]);

  return (
    <div className="space-y-8">
      <header className="space-y-2">
        <h1 className="text-2xl font-semibold text-black dark:text-zinc-50">
          Home
          </h1>
        <p className="text-sm text-zinc-600 dark:text-zinc-400">
          Select an agent and start a conversation.
        </p>
        {agentsState.status === "failed" ? (
          <div className="rounded-lg border border-red-500/20 bg-red-500/5 p-3 text-sm text-red-200">
            <div className="font-medium text-red-100">Failed to load agents</div>
            <div className="text-red-200/90">{agentsState.error || "Unknown error"}.</div>
            <div className="mt-2 text-xs text-red-200/80">
              Check that the backend is running and MongoDB is up, then retry.
              Backend URL:{" "}
              <code className="rounded bg-black/20 px-1 py-0.5">
                {process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000"}
              </code>
            </div>
            <button
              className="mt-3 rounded-md bg-red-600 px-3 py-1.5 text-xs font-medium text-white"
              onClick={() => dispatch(fetchAgents())}
            >
              Retry
            </button>
        </div>
        ) : null}
      </header>

      <section className="space-y-3 rounded-xl border border-black/[.08] bg-white p-4 dark:border-white/[.145] dark:bg-black">
        <h2 className="font-medium text-black dark:text-zinc-50">New conversation</h2>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
          <select
            className="rounded-md border border-black/[.08] bg-white px-3 py-2 dark:border-white/[.145] dark:bg-black dark:text-zinc-50"
            value={selectedAgent}
            onChange={(e) => setSelectedAgent(e.target.value)}
            disabled={agents.length === 0}
          >
            {agents.length === 0 ? (
              <option value="">
                {agentsState.status === "loading" ? "Loading agents…" : "No agents available"}
              </option>
            ) : null}
            {agents.map((a) => (
              <option key={a.key} value={a.key}>
                {a.name}
              </option>
            ))}
          </select>
          <button
            className="rounded-md bg-black px-4 py-2 text-white dark:bg-zinc-50 dark:text-black"
            disabled={!selectedAgent || agents.length === 0}
            onClick={async () => {
              if (!selectedAgent) return;
              const res = await dispatch(createConversation(selectedAgent));
              if (createConversation.fulfilled.match(res)) {
                window.location.href = `/chat/${res.payload.id}`;
              }
            }}
          >
            Start
          </button>
        </div>
        {selectedAgent && agentByKey.has(selectedAgent) && (
          <AgentTools agent={agentByKey.get(selectedAgent)} />
        )}
      </section>

      <section className="space-y-3">
        <h2 className="font-medium text-black dark:text-zinc-50">Conversations</h2>
        <div className="space-y-2">
          {conversations.map((c) => (
            <div
              key={c.id}
              className="flex items-stretch justify-between gap-3 rounded-lg border border-black/[.08] bg-white p-3 hover:bg-black/[.02] dark:border-white/[.145] dark:bg-black dark:hover:bg-white/[.04]"
            >
              <Link href={`/chat/${c.id}`} className="min-w-0 flex-1">
                <div className="flex items-center justify-between gap-4">
                  <div className="min-w-0">
                    <div className="truncate font-medium text-black dark:text-zinc-50">
                      {c.title || "Untitled conversation"}
                    </div>
                    <div className="mt-1 text-xs text-zinc-600 dark:text-zinc-400">
                      <span className="inline-flex items-center gap-2">
                        <span
                          className="inline-block h-2.5 w-2.5 rounded-full"
                          style={{ backgroundColor: agentByKey.get(c.agentKey)?.color }}
                        />
                        {agentByKey.get(c.agentKey)?.name || c.agentKey}
                      </span>
                    </div>
                  </div>
                </div>
              </Link>

              <button
                className="rounded-md border border-red-500/30 bg-red-500/5 px-3 py-2 text-xs text-red-700 hover:bg-red-500/10 dark:text-red-200"
                onClick={async (e) => {
                  e.preventDefault();
                  e.stopPropagation();
                  const ok = window.confirm(
                    `Delete \"${c.title || "Untitled conversation"}\"? This cannot be undone.`
                  );
                  if (!ok) return;
                  await dispatch(deleteConversation(c.id));
                }}
                title="Delete conversation"
          >
                Delete
              </button>
            </div>
          ))}
          {conversations.length === 0 ? (
            <div className="text-sm text-zinc-600 dark:text-zinc-400">
              No conversations yet.
            </div>
          ) : null}
        </div>
      </section>
    </div>
  );
}
