"use client";

import { useEffect, useMemo, useState } from "react";
import { useAppDispatch, useAppSelector } from "@/store/hooks";
import {
  ApiErrorPayload,
  createAgent,
  deleteAgent,
  fetchAgents,
  updateAgent,
} from "@/store/slices/agentsSlice";

function normalizeTools(value: string): string[] {
  return value
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
}

function formatApiError(payload?: ApiErrorPayload): string {
  if (!payload) return "Request failed";
  if (typeof payload.message === "string" && payload.message) return payload.message;
  // FastAPI validation errors look like: { detail: [{ loc: [...], msg: "...", type: "..."}, ...] }
  const detail: any = (payload as any).detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    const parts = detail
      .map((d) => {
        const loc = Array.isArray(d?.loc) ? d.loc.join(".") : "";
        const msg = d?.msg || d?.message || JSON.stringify(d);
        return loc ? `${loc}: ${msg}` : String(msg);
      })
      .filter(Boolean);
    if (parts.length) return parts.join("\n");
  }
  if (typeof payload.error === "string" && payload.error) return payload.error;
  return "Request failed";
}

export default function AgentsPage() {
  const dispatch = useAppDispatch();
  const agentsState = useAppSelector((s) => s.agents);
  const { agents, status, error } = agentsState;

  const [newKey, setNewKey] = useState("");
  const [newName, setNewName] = useState("");
  const [newDescription, setNewDescription] = useState("");
  const [newColor, setNewColor] = useState("#2563EB");
  const [newSystemPrompt, setNewSystemPrompt] = useState("");
  const [newTools, setNewTools] = useState("");

  const [editingId, setEditingId] = useState<string | null>(null);
  const editingAgent = useMemo(
    () => (editingId ? agents.find((a) => a.id === editingId) || null : null),
    [agents, editingId]
  );

  const [editName, setEditName] = useState("");
  const [editDescription, setEditDescription] = useState("");
  const [editColor, setEditColor] = useState("#2563EB");
  const [editSystemPrompt, setEditSystemPrompt] = useState("");
  const [editTools, setEditTools] = useState("");

  useEffect(() => {
    dispatch(fetchAgents());
  }, [dispatch]);

  useEffect(() => {
    if (!editingAgent) return;
    setEditName(editingAgent.name);
    setEditDescription(editingAgent.description);
    setEditColor(editingAgent.color);
    setEditSystemPrompt(editingAgent.systemPrompt);
    setEditTools((editingAgent.toolsEnabled || []).join(", "));
  }, [editingAgent]);

  return (
    <div className="space-y-6">
      <header className="space-y-1">
        <h1 className="text-xl font-semibold text-black dark:text-zinc-50">Agents</h1>
        <p className="text-sm text-black/60 dark:text-white/60">
          Create, edit, and delete agents. Agent keys are stable identifiers used by conversations.
        </p>
      </header>

      <section className="space-y-3 rounded-xl border border-black/[.08] bg-white p-4 dark:border-white/[.145] dark:bg-black">
        <div className="flex items-center justify-between gap-3">
          <h2 className="font-medium text-black dark:text-zinc-50">Create agent</h2>
          <button
            className="rounded-md border border-black/[.08] px-3 py-2 text-sm text-black hover:bg-black/[.04] dark:border-white/[.145] dark:text-zinc-50 dark:hover:bg-white/[.06]"
            onClick={() => dispatch(fetchAgents())}
          >
            Refresh
          </button>
        </div>

        {error ? (
          <div className="rounded-md border border-red-500/30 bg-red-500/5 p-3 text-sm text-red-700 dark:text-red-200">
            {error}
          </div>
        ) : null}

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <label className="space-y-1">
            <div className="text-xs font-medium text-black/70 dark:text-white/70">
              Key
              <span className="ml-2 text-[11px] font-normal text-black/40 dark:text-white/40">
                (lowercase letters/digits/_/- only)
              </span>
            </div>
            <input
              className="w-full rounded-md border border-black/[.08] bg-white px-3 py-2 text-sm dark:border-white/[.145] dark:bg-black dark:text-zinc-50"
              placeholder="travel"
              value={newKey}
              onChange={(e) => setNewKey(e.target.value.toLowerCase())}
            />
          </label>
          <label className="space-y-1">
            <div className="text-xs font-medium text-black/70 dark:text-white/70">Name</div>
            <input
              className="w-full rounded-md border border-black/[.08] bg-white px-3 py-2 text-sm dark:border-white/[.145] dark:bg-black dark:text-zinc-50"
              placeholder="Travel"
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
            />
          </label>
          <label className="space-y-1 sm:col-span-2">
            <div className="text-xs font-medium text-black/70 dark:text-white/70">Description</div>
            <input
              className="w-full rounded-md border border-black/[.08] bg-white px-3 py-2 text-sm dark:border-white/[.145] dark:bg-black dark:text-zinc-50"
              placeholder="Helps plan trips, itineraries, and travel logistics."
              value={newDescription}
              onChange={(e) => setNewDescription(e.target.value)}
            />
          </label>
          <label className="space-y-1">
            <div className="text-xs font-medium text-black/70 dark:text-white/70">
              Color
              <span className="ml-2 text-[11px] font-normal text-black/40 dark:text-white/40">
                (#RRGGBB)
              </span>
            </div>
            <input
              className="w-full rounded-md border border-black/[.08] bg-white px-3 py-2 text-sm dark:border-white/[.145] dark:bg-black dark:text-zinc-50"
              placeholder="#2563EB"
              value={newColor}
              onChange={(e) => setNewColor(e.target.value)}
            />
          </label>
          <label className="space-y-1">
            <div className="text-xs font-medium text-black/70 dark:text-white/70">
              Tools (comma-separated)
            </div>
            <input
              className="w-full rounded-md border border-black/[.08] bg-white px-3 py-2 text-sm dark:border-white/[.145] dark:bg-black dark:text-zinc-50"
              placeholder="weather, unit_converter"
              value={newTools}
              onChange={(e) => setNewTools(e.target.value)}
            />
          </label>
          <label className="space-y-1 sm:col-span-2">
            <div className="text-xs font-medium text-black/70 dark:text-white/70">System prompt</div>
            <textarea
              className="min-h-[120px] w-full rounded-md border border-black/[.08] bg-white px-3 py-2 text-sm dark:border-white/[.145] dark:bg-black dark:text-zinc-50"
              placeholder="You are a helpful travel expert..."
              value={newSystemPrompt}
              onChange={(e) => setNewSystemPrompt(e.target.value)}
            />
          </label>
        </div>

        <button
          className="rounded-md bg-black px-4 py-2 text-sm text-white hover:opacity-90 disabled:opacity-50 dark:bg-zinc-50 dark:text-black"
          disabled={!newKey || !newName || !newDescription || !newColor || !newSystemPrompt}
          onClick={async () => {
            const res = await dispatch(
              createAgent({
                key: newKey.trim(),
                name: newName.trim(),
                description: newDescription.trim(),
                color: newColor.trim(),
                systemPrompt: newSystemPrompt.trim(),
                toolsEnabled: normalizeTools(newTools),
              })
            );
            if (createAgent.fulfilled.match(res)) {
              setNewKey("");
              setNewName("");
              setNewDescription("");
              setNewColor("#2563EB");
              setNewSystemPrompt("");
              setNewTools("");
            } else {
              window.alert(formatApiError(res.payload as ApiErrorPayload));
            }
          }}
        >
          Create
        </button>
      </section>

      <section className="space-y-3">
        <div className="flex items-center justify-between gap-3">
          <h2 className="font-medium text-black dark:text-zinc-50">Existing agents</h2>
          <div className="text-sm text-black/60 dark:text-white/60">
            {status === "loading" ? "Loading…" : `${agents.length} total`}
          </div>
        </div>

        <div className="grid grid-cols-1 gap-3">
          {agents.map((a) => (
            <div
              key={a.id}
              className="rounded-xl border border-black/[.08] bg-white p-4 dark:border-white/[.145] dark:bg-black"
            >
              <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span
                      className="inline-block h-3 w-3 rounded-full"
                      style={{ backgroundColor: a.color }}
                      title={a.color}
                    />
                    <div className="font-medium text-black dark:text-zinc-50">
                      {a.name}{" "}
                      <span className="text-black/50 dark:text-white/50">({a.key})</span>
                    </div>
                  </div>
                  <div className="text-sm text-black/70 dark:text-white/70">{a.description}</div>
                  {a.toolsEnabled?.length ? (
                    <div className="text-xs text-black/60 dark:text-white/60">
                      Tools: {a.toolsEnabled.join(", ")}
                    </div>
                  ) : (
                    <div className="text-xs text-black/40 dark:text-white/40">Tools: none</div>
                  )}
                </div>

                <div className="flex flex-wrap gap-2">
                  <button
                    className="rounded-md border border-black/[.08] px-3 py-2 text-sm text-black hover:bg-black/[.04] dark:border-white/[.145] dark:text-zinc-50 dark:hover:bg-white/[.06]"
                    onClick={() => setEditingId(a.id)}
                  >
                    Edit
                  </button>
                  <button
                    className="rounded-md border border-red-500/30 bg-red-500/5 px-3 py-2 text-sm text-red-700 hover:bg-red-500/10 dark:text-red-200"
                    onClick={async () => {
                      const ok = window.confirm(
                        `Delete agent "${a.name}" (${a.key})?\n\nIf any conversations use this agent, deletion will be blocked.`
                      );
                      if (!ok) return;
                      const res = await dispatch(deleteAgent(a.id));
                      if (!deleteAgent.fulfilled.match(res)) {
                        window.alert(formatApiError(res.payload as ApiErrorPayload));
                      }
                    }}
                  >
                    Delete
                  </button>
                </div>
              </div>

              {editingId === a.id ? (
                <div className="mt-4 space-y-3 border-t border-black/[.08] pt-4 dark:border-white/[.145]">
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                    <label className="space-y-1">
                      <div className="text-xs font-medium text-black/70 dark:text-white/70">
                        Name
                      </div>
                      <input
                        className="w-full rounded-md border border-black/[.08] bg-white px-3 py-2 text-sm dark:border-white/[.145] dark:bg-black dark:text-zinc-50"
                        value={editName}
                        onChange={(e) => setEditName(e.target.value)}
                      />
                    </label>
                    <label className="space-y-1">
                      <div className="text-xs font-medium text-black/70 dark:text-white/70">
                        Color
                      </div>
                      <input
                        className="w-full rounded-md border border-black/[.08] bg-white px-3 py-2 text-sm dark:border-white/[.145] dark:bg-black dark:text-zinc-50"
                        value={editColor}
                        onChange={(e) => setEditColor(e.target.value)}
                      />
                    </label>
                    <label className="space-y-1 sm:col-span-2">
                      <div className="text-xs font-medium text-black/70 dark:text-white/70">
                        Description
                      </div>
                      <input
                        className="w-full rounded-md border border-black/[.08] bg-white px-3 py-2 text-sm dark:border-white/[.145] dark:bg-black dark:text-zinc-50"
                        value={editDescription}
                        onChange={(e) => setEditDescription(e.target.value)}
                      />
                    </label>
                    <label className="space-y-1 sm:col-span-2">
                      <div className="text-xs font-medium text-black/70 dark:text-white/70">
                        Tools (comma-separated)
                      </div>
                      <input
                        className="w-full rounded-md border border-black/[.08] bg-white px-3 py-2 text-sm dark:border-white/[.145] dark:bg-black dark:text-zinc-50"
                        value={editTools}
                        onChange={(e) => setEditTools(e.target.value)}
                      />
                    </label>
                    <label className="space-y-1 sm:col-span-2">
                      <div className="text-xs font-medium text-black/70 dark:text-white/70">
                        System prompt
                      </div>
                      <textarea
                        className="min-h-[120px] w-full rounded-md border border-black/[.08] bg-white px-3 py-2 text-sm dark:border-white/[.145] dark:bg-black dark:text-zinc-50"
                        value={editSystemPrompt}
                        onChange={(e) => setEditSystemPrompt(e.target.value)}
                      />
                    </label>
                  </div>

                  <div className="flex flex-wrap gap-2">
                    <button
                      className="rounded-md bg-black px-4 py-2 text-sm text-white hover:opacity-90 dark:bg-zinc-50 dark:text-black"
                      onClick={async () => {
                        const res = await dispatch(
                          updateAgent({
                            id: a.id,
                            patch: {
                              name: editName.trim(),
                              description: editDescription.trim(),
                              color: editColor.trim(),
                              systemPrompt: editSystemPrompt.trim(),
                              toolsEnabled: normalizeTools(editTools),
                            },
                          })
                        );
                        if (updateAgent.fulfilled.match(res)) {
                          setEditingId(null);
                        } else {
                          window.alert(formatApiError(res.payload as ApiErrorPayload));
                        }
                      }}
                    >
                      Save
                    </button>
                    <button
                      className="rounded-md border border-black/[.08] px-4 py-2 text-sm text-black hover:bg-black/[.04] dark:border-white/[.145] dark:text-zinc-50 dark:hover:bg-white/[.06]"
                      onClick={() => setEditingId(null)}
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              ) : null}
            </div>
          ))}

          {agents.length === 0 ? (
            <div className="rounded-xl border border-black/[.08] bg-white p-4 text-sm text-black/70 dark:border-white/[.145] dark:bg-black dark:text-white/70">
              No agents found.
            </div>
          ) : null}
        </div>
      </section>
    </div>
  );
}

