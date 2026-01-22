"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useMemo } from "react";

import { useAppDispatch, useAppSelector } from "@/store/hooks";
import {
  deleteConversation,
  fetchConversations,
} from "@/store/slices/conversationsSlice";

export function AppShell({ children }: { children: React.ReactNode }) {
  const dispatch = useAppDispatch();
  const router = useRouter();
  const pathname = usePathname();

  const conversationsState = useAppSelector((s) => s.conversations);
  const { conversations, status } = conversationsState;

  const currentConversationId = useMemo(() => {
    const match = pathname.match(/^\/chat\/([^/]+)$/);
    return match?.[1] || null;
  }, [pathname]);

  const currentConversation = useMemo(() => {
    if (!currentConversationId) return null;
    return conversations.find((c) => c.id === currentConversationId) || null;
  }, [conversations, currentConversationId]);

  useEffect(() => {
    if (status === "idle") dispatch(fetchConversations());
  }, [dispatch, status]);

  return (
    <div className="min-h-screen bg-zinc-50 font-sans dark:bg-black">
      <nav className="sticky top-0 z-10 border-b border-black/[.08] bg-white/90 backdrop-blur dark:border-white/[.145] dark:bg-black/80">
        <div className="mx-auto flex max-w-4xl items-center gap-3 px-6 py-3">
          <Link
            href="/"
            className="font-semibold text-black hover:opacity-80 dark:text-zinc-50"
          >
            LLM Chat
          </Link>

          <Link
            href="/agents"
            className="rounded-md px-2 py-1 text-sm text-black/70 hover:bg-black/[.04] hover:text-black dark:text-white/70 dark:hover:bg-white/[.06] dark:hover:text-white"
          >
            Agents
          </Link>

          <div className="flex-1" />

          <select
            className="hidden max-w-[360px] rounded-md border border-black/[.08] bg-white px-3 py-2 text-sm text-black sm:block dark:border-white/[.145] dark:bg-black dark:text-zinc-50"
            value={currentConversationId || ""}
            onChange={(e) => {
              const id = e.target.value;
              if (!id) return;
              router.push(`/chat/${id}`);
            }}
            disabled={conversations.length === 0}
          >
            {!currentConversationId ? (
              <option value="">
                {conversations.length ? "Select a conversation…" : "No conversations"}
              </option>
            ) : null}
            {conversations.map((c) => (
              <option key={c.id} value={c.id}>
                {c.title || "Untitled conversation"}
              </option>
            ))}
          </select>

          {currentConversationId ? (
            <button
              className="rounded-md border border-red-500/30 bg-red-500/5 px-3 py-2 text-sm text-red-700 hover:bg-red-500/10 dark:text-red-200"
              onClick={async () => {
                if (!currentConversationId) return;
                const label =
                  currentConversation?.title || `Conversation ${currentConversationId}`;
                const ok = window.confirm(`Delete "${label}"? This cannot be undone.`);
                if (!ok) return;
                const res = await dispatch(deleteConversation(currentConversationId));
                if (deleteConversation.fulfilled.match(res)) {
                  router.push("/");
                }
              }}
              title="Delete conversation"
            >
              Delete
            </button>
          ) : null}

          <button
            className="rounded-md bg-black px-3 py-2 text-sm text-white hover:opacity-90 dark:bg-zinc-50 dark:text-black"
            onClick={() => router.push("/")}
            title="Start a new chat"
          >
            New chat
          </button>
        </div>

        <div className="mx-auto max-w-4xl px-6 pb-3 sm:hidden">
          <select
            className="w-full rounded-md border border-black/[.08] bg-white px-3 py-2 text-sm text-black dark:border-white/[.145] dark:bg-black dark:text-zinc-50"
            value={currentConversationId || ""}
            onChange={(e) => {
              const id = e.target.value;
              if (!id) return;
              router.push(`/chat/${id}`);
            }}
            disabled={conversations.length === 0}
          >
            {!currentConversationId ? (
              <option value="">
                {conversations.length ? "Select a conversation…" : "No conversations"}
              </option>
            ) : null}
            {conversations.map((c) => (
              <option key={c.id} value={c.id}>
                {c.title || "Untitled conversation"}
              </option>
            ))}
          </select>
        </div>
      </nav>

      <div className="px-6 py-6">
        <div className="mx-auto max-w-4xl">{children}</div>
      </div>
    </div>
  );
}

