import type { ModelId } from "../types";

export type ChatEventName =
  | "reasoning"
  | "content"
  | "search"
  | "citations"
  | "title"
  | "done"
  | "error";

export interface ChatEvent {
  event: ChatEventName;
  data: unknown;
}

export interface ChatRequestBody {
  conversation_id: number;
  content: string;
  model: ModelId;
  thinking: boolean;
  web_search: boolean;
}

export type CloseReason = "done" | "error" | "aborted";

export interface StreamHandlers {
  onEvent(e: ChatEvent): void;
  onClose(reason: CloseReason, payload?: unknown): void;
  signal: AbortSignal;
}

function getToken(): string | null {
  try {
    return localStorage.getItem("ds_token");
  } catch {
    return null;
  }
}

export async function streamChat(
  body: ChatRequestBody,
  handlers: StreamHandlers,
  fetchImpl: typeof fetch = fetch,
): Promise<void> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;

  let res: Response;
  try {
    res = await fetchImpl("/api/chat/stream", {
      method: "POST",
      headers,
      body: JSON.stringify(body),
      signal: handlers.signal,
    });
  } catch (err) {
    handlers.onClose(handlers.signal.aborted ? "aborted" : "error", err);
    return;
  }

  if (!res.ok) {
    let message = `请求失败（状态码 ${res.status}）`;
    try {
      const parsed = (await res.json()) as { detail?: string };
      if (parsed?.detail) message = parsed.detail;
    } catch {
      /* 忽略 */
    }
    handlers.onClose("error", { message });
    return;
  }

  if (!res.body) {
    handlers.onClose("error", { message: "浏览器不支持流式响应" });
    return;
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let closed = false;

  const dispatch = (rawBlock: string): boolean => {
    let eventName = "message";
    const dataLines: string[] = [];
    for (const line of rawBlock.split("\n")) {
      if (line.startsWith("event:")) eventName = line.slice(6).trim();
      else if (line.startsWith("data:")) dataLines.push(line.slice(5).trimStart());
    }
    if (eventName === "message") return false;
    const raw = dataLines.join("\n");
    let data: unknown = raw;
    if (raw) {
      try {
        data = JSON.parse(raw);
      } catch {
        data = raw;
      }
    }
    handlers.onEvent({ event: eventName as ChatEventName, data });

    if (eventName === "done") {
      handlers.onClose("done", data);
      return true;
    }
    if (eventName === "error") {
      handlers.onClose("error", data);
      return true;
    }
    return false;
  };

  try {
    while (!closed) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      let idx = buffer.indexOf("\n\n");
      while (idx !== -1) {
        const block = buffer.slice(0, idx);
        buffer = buffer.slice(idx + 2);
        if (block.trim()) {
          closed = dispatch(block);
          if (closed) break;
        }
        idx = buffer.indexOf("\n\n");
      }
    }
    if (!closed) handlers.onClose("done");
  } catch (err) {
    handlers.onClose(handlers.signal.aborted ? "aborted" : "error", err);
  } finally {
    try {
      reader.cancel();
    } catch {
      /* 忽略 */
    }
  }
}
