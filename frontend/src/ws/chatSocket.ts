import { upsertMessage } from "@/store/slices/messagesSlice";
import type { AppDispatch } from "@/store/store";

type ReadyEvent = { type: "ready"; conversationId: string; agentKey: string };
type ErrorEvent = { type: "error"; message: string };
type MessageEvent = { type: "message"; message: any };

type ServerEvent = ReadyEvent | ErrorEvent | MessageEvent;

export function connectChatSocket(
  conversationId: string,
  dispatch: AppDispatch,
  handlers?: {
    onReady?: (ev: ReadyEvent) => void;
    onError?: (ev: ErrorEvent) => void;
  }
) {
  // Default to 127.0.0.1 to avoid localhost -> IPv6 (::1) resolution issues on some systems.
  const base = process.env.NEXT_PUBLIC_WS_URL || "ws://127.0.0.1:8000";
  const ws = new WebSocket(`${base}/ws/conversations/${conversationId}`);

  ws.onmessage = (ev) => {
    try {
      const data = JSON.parse(ev.data) as ServerEvent;
      if (data.type === "ready") {
        handlers?.onReady?.(data);
      } else if (data.type === "error") {
        handlers?.onError?.(data);
      } else if (data.type === "message") {
        dispatch(upsertMessage(data.message));
      }
    } catch {
      // ignore
    }
  };

  return ws;
}

