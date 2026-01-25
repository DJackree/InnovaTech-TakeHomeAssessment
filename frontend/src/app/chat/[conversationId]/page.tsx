"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useParams } from "next/navigation";

import { useAppDispatch, useAppSelector } from "@/store/hooks";
import { fetchAgents } from "@/store/slices/agentsSlice";
import { fetchConversationMessages } from "@/store/slices/messagesSlice";
import { connectChatSocket } from "@/ws/chatSocket";
import { AgentBadge } from "@/components/AgentBadge";
import { AgentTools } from "@/components/AgentTools";
import { hexToRgba } from "@/ui/agentColor";

export default function ChatPage() {
  const params = useParams<{ conversationId: string }>();
  const conversationId = params.conversationId;

  const dispatch = useAppDispatch();
  const agents = useAppSelector((s) => s.agents.agents);
  const messages = useAppSelector(
    (s) => s.messages.messagesByConversationId[conversationId] || []
  );
  const convoMeta = useAppSelector(
    (s) => s.messages.conversationMetaById[conversationId]
  );
  const agent = agents.find((a) => a.key === convoMeta?.agentKey);

  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimerRef = useRef<number | null>(null);
  const reconnectAttemptRef = useRef(0);
  const bottomRef = useRef<HTMLDivElement | null>(null);
  const [text, setText] = useState("");
  const [connected, setConnected] = useState(false);
  const [wsError, setWsError] = useState<string | null>(null);

  useEffect(() => {
    dispatch(fetchConversationMessages(conversationId));
    if (agents.length === 0) dispatch(fetchAgents());
  }, [dispatch, conversationId]);

  useEffect(() => {
    let isActive = true;
    setConnected(false);
    setWsError(null);

    const clearReconnectTimer = () => {
      if (reconnectTimerRef.current != null) {
        window.clearTimeout(reconnectTimerRef.current);
        reconnectTimerRef.current = null;
      }
    };

    const scheduleReconnect = () => {
      clearReconnectTimer();
      if (!isActive) return;

      const attempt = reconnectAttemptRef.current;
      // Exponential backoff with a cap (and a touch of jitter).
      const baseMs = Math.min(10_000, 500 * Math.pow(2, attempt));
      const jitterMs = Math.floor(Math.random() * 250);
      const delayMs = baseMs + jitterMs;

      reconnectTimerRef.current = window.setTimeout(() => {
        if (!isActive) return;
        openSocket();
      }, delayMs);
    };

    const openSocket = () => {
      // Clean up any previous socket.
      try {
        wsRef.current?.close();
      } catch {
        // ignore
      }
      wsRef.current = null;

      const ws = connectChatSocket(conversationId, dispatch, {
        onReady: () => {
          if (!isActive) return;
          reconnectAttemptRef.current = 0;
          setConnected(true);
          setWsError(null);
          clearReconnectTimer();
        },
        onError: (e) => {
          if (!isActive) return;
          setWsError(e.message);
        },
      });

      wsRef.current = ws;

      ws.onopen = () => {
        if (!isActive) return;
        // Some servers may send a separate "ready" event; we still consider the socket connected.
        setConnected(true);
        setWsError(null);
      };

      ws.onclose = () => {
        if (!isActive) return;
        setConnected(false);
        // Only reconnect if this wasn't an intentional teardown.
        reconnectAttemptRef.current += 1;
        setWsError("Disconnected. Reconnecting…");
        scheduleReconnect();
      };

      ws.onerror = () => {
        if (!isActive) return;
        // In some environments, `onerror` may fire transiently even when the socket is open.
        // Only surface this as an error if we're not actually connected.
        if (ws.readyState !== WebSocket.OPEN) {
          setWsError("WebSocket connection error. Reconnecting…");
        }
      };
    };

    openSocket();

    return () => {
      isActive = false;
      clearReconnectTimer();
      try {
        wsRef.current?.close();
      } catch {
        // ignore
      }
      wsRef.current = null;
    };
  }, [conversationId, dispatch]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length]);

  const statusText = useMemo(() => {
    if (connected) return "Connected";
    return "Disconnected";
  }, [connected]);

  return (
    <div className="flex flex-col gap-4">
      <header className="flex items-center justify-between rounded-xl border border-black/[.08] bg-white p-4 dark:border-white/[.145] dark:bg-black">
        <div className="min-w-0">
          <div className="text-sm text-zinc-600 dark:text-zinc-400">Chat</div>
          <div className="truncate font-medium text-black dark:text-zinc-50">
            {convoMeta?.title || conversationId}
          </div>
          <div className="mt-2">
            <AgentBadge agent={agent} />
            <AgentTools agent={agent} />
          </div>
        </div>
        <div className="text-xs text-zinc-600 dark:text-zinc-400">{statusText}</div>
      </header>

      <main className="flex-1 rounded-xl border border-black/[.08] bg-white p-4 dark:border-white/[.145] dark:bg-black">
        <div className="flex flex-col gap-3">
          {messages.map((m) => (
            <div
              key={m.id}
              className={
                m.role === "tool"
                  ? "mx-auto w-full rounded-lg border border-black/[.08] bg-zinc-50 px-3 py-2 text-xs text-black/80 dark:border-white/[.145] dark:bg-white/[.06] dark:text-white/80"
                  : `max-w-[85%] rounded-lg px-3 py-2 text-sm ${
                      m.role === "user"
                        ? "ml-auto bg-black text-white dark:bg-zinc-50 dark:text-black"
                        : "mr-auto bg-zinc-100 text-black dark:bg-white/[.08] dark:text-zinc-50"
                    }`
              }
              style={
                m.role === "assistant" && agent?.color
                  ? {
                      borderLeft: `4px solid ${agent.color}`,
                      backgroundColor: hexToRgba(agent.color, 0.12),
                    }
                  : undefined
              }
            >
              <div className="opacity-80 text-[10px]">
                {m.role} · {m.agentKey}
              </div>
              <div className="whitespace-pre-wrap">{m.content}</div>
            </div>
          ))}
          {messages.length === 0 ? (
            <div className="text-sm text-zinc-600 dark:text-zinc-400">
              No messages yet. Say hi!
            </div>
          ) : null}
          <div ref={bottomRef} />
        </div>
      </main>

      {wsError ? (
        <div className="rounded-lg border border-red-500/20 bg-red-500/5 p-3 text-sm text-red-200">
          <div className="font-medium text-red-100">WebSocket error</div>
          <div className="text-red-200/90">{wsError}</div>
        </div>
      ) : null}

      <form
        className="flex gap-2 rounded-xl border border-black/[.08] bg-white p-3 dark:border-white/[.145] dark:bg-black"
        onSubmit={(e) => {
          e.preventDefault();
          const content = text.trim();
          if (!content) return;
          const ws = wsRef.current;
          if (!ws || ws.readyState !== WebSocket.OPEN) {
            setWsError("Not connected. Please wait for the connection to establish.");
            return;
          }
          ws.send(JSON.stringify({ type: "user_message", content }));
          setText("");
        }}
      >
        <input
          className="flex-1 rounded-md border border-black/[.08] bg-white px-3 py-2 text-sm dark:border-white/[.145] dark:bg-black dark:text-zinc-50"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Type your message…"
          disabled={!connected}
        />
        <button
          className="rounded-md bg-black px-4 py-2 text-sm text-white dark:bg-zinc-50 dark:text-black"
          type="submit"
          disabled={!connected}
        >
          Send
        </button>
      </form>
    </div>
  );
}

