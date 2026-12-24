import { create } from "zustand";
import {
  createConversation,
  listConversations,
  listMessages,
  removeConversation,
  renameConversation,
} from "../api/conversations";
import { streamChat } from "../api/sse";
import { createThrottled } from "../lib/throttle";
import type { ChatEvent } from "../api/sse";
import type { Conversation, Message, ModelId } from "../types";

interface SendOptions {
  model: ModelId;
  thinking: boolean;
  webSearch: boolean;
}

interface ChatState {
  conversations: Conversation[];
  activeId: number | null;
  messages: Message[];
  streaming: boolean;
  searching: boolean;
  streamError: string | null;
  loading: boolean;

  loadConversations: () => Promise<void>;
  selectConversation: (id: number | null) => Promise<void>;
  newConversation: () => Promise<void>;
  rename: (id: number, title: string) => Promise<void>;
  remove: (id: number) => Promise<void>;
  send: (content: string, opts: SendOptions) => Promise<void>;
  stop: () => void;
  reset: () => void;
}

let controller: AbortController | null = null;
let tempId = -1;

function appendToLast(list: Message[], patch: Partial<Message>): Message[] {
  if (list.length === 0) return list;
  const copy = list.slice();
  const last = copy[copy.length - 1];
  copy[copy.length - 1] = { ...last, ...patch };
  return copy;
}

export const useChatStore = create<ChatState>((set, get) => ({
  conversations: [],
  activeId: null,
  messages: [],
  streaming: false,
  searching: false,
  streamError: null,
  loading: false,

  loadConversations: async () => {
    const rows = await listConversations();
    const sorted = rows.slice().sort((a, b) => b.updated_at.localeCompare(a.updated_at));
    const { activeId } = get();
    set({ conversations: sorted });
    if (activeId === null && sorted.length > 0) {
      await get().selectConversation(sorted[0].id);
    }
  },

  selectConversation: async (id) => {
    // 切换会话时先把正在进行的流停掉，否则 streaming 标记会残留，新会话发不出消息。
    const wasStreaming = get().streaming;
    if (wasStreaming) {
      controller?.abort();
      controller = null;
    }
    if (id === null) {
      set({ activeId: null, messages: [], streamError: null, streaming: false, searching: false });
      return;
    }
    set({
      activeId: id,
      loading: true,
      streamError: null,
      streaming: false,
      searching: false,
    });
    try {
      const rows = await listMessages(id);
      set({ messages: rows, loading: false });
    } catch {
      set({ messages: [], loading: false });
    }
  },

  newConversation: async () => {
    if (get().streaming) {
      controller?.abort();
      controller = null;
    }
    const conv = await createConversation();
    set((s) => ({
      conversations: [conv, ...s.conversations],
      activeId: conv.id,
      messages: [],
      streamError: null,
      streaming: false,
      searching: false,
    }));
  },

  rename: async (id, title) => {
    const prev = get().conversations;
    set((s) => ({
      conversations: s.conversations.map((c) => (c.id === id ? { ...c, title } : c)),
    }));
    try {
      await renameConversation(id, title);
    } catch {
      set({ conversations: prev });
      throw new Error("重命名失败");
    }
  },

  remove: async (id) => {
    await removeConversation(id);
    set((s) => ({
      conversations: s.conversations.filter((c) => c.id !== id),
      activeId: s.activeId === id ? null : s.activeId,
      messages: s.activeId === id ? [] : s.messages,
    }));
  },

  send: async (content, opts) => {
    const text = content.trim();
    if (!text || get().streaming) return;

    let activeId = get().activeId;
    if (activeId === null) {
      const conv = await createConversation();
      activeId = conv.id;
      set((s) => ({
        conversations: [conv, ...s.conversations],
        activeId: conv.id,
        messages: [],
      }));
    }

    controller = new AbortController();

    const userMsg: Message = {
      id: tempId--,
      role: "user",
      content: text,
      reasoning_content: null,
      citations: null,
      model: opts.model,
      thinking: opts.thinking,
      web_search: opts.webSearch,
      status: "completed",
      created_at: new Date().toISOString(),
    };
    const assistantMsg: Message = {
      id: tempId--,
      role: "assistant",
      content: "",
      reasoning_content: "",
      citations: null,
      model: opts.model,
      thinking: opts.thinking,
      web_search: opts.webSearch,
      status: "streaming",
      created_at: new Date().toISOString(),
    };

    set((s) => ({
      messages: [...s.messages, userMsg, assistantMsg],
      streaming: true,
      searching: false,
      streamError: null,
    }));

    let accContent = "";
    let accReasoning = "";
    let accCitations: Message["citations"] = null;

    const flush = createThrottled(() => {
      set((s) => ({
        messages: appendToLast(s.messages, {
          content: accContent,
          reasoning_content: accReasoning,
        }),
      }));
    }, 50);

    const applyNow = (patch: Partial<Message>) => {
      flush.cancel();
      set((s) => ({ messages: appendToLast(s.messages, patch) }));
    };

    try {
      await streamChat(
        {
          conversation_id: activeId,
          content: text,
          model: opts.model,
          thinking: opts.thinking,
          web_search: opts.webSearch,
        },
        {
          signal: controller.signal,
          onEvent: (e: ChatEvent) => {
            if (e.event === "reasoning") {
              accReasoning += (e.data as { delta?: string }).delta ?? "";
              flush.schedule();
            } else if (e.event === "content") {
              accContent += (e.data as { delta?: string }).delta ?? "";
              flush.schedule();
            } else if (e.event === "search") {
              const d = e.data as { status?: string; count?: number };
              set({ searching: d.status === "searching" });
            } else if (e.event === "citations") {
              accCitations = (e.data as Message["citations"]) ?? null;
              flush.schedule();
            } else if (e.event === "title") {
              const title = (e.data as { title?: string }).title;
              if (title) {
                set((s) => ({
                  conversations: s.conversations.map((c) =>
                    c.id === activeId ? { ...c, title } : c,
                  ),
                }));
              }
            }
          },
          onClose: (reason, payload) => {
            if (reason === "done") {
              const id = (payload as { message_id?: number } | undefined)?.message_id;
              applyNow({
                id: id ?? assistantMsg.id,
                content: accContent,
                reasoning_content: accReasoning,
                citations: accCitations,
                status: "completed",
              });
            } else if (reason === "aborted") {
              applyNow({
                content: accContent,
                reasoning_content: accReasoning,
                status: "aborted",
              });
            } else {
              const msg = (payload as { message?: string } | undefined)?.message;
              applyNow({
                content: accContent,
                reasoning_content: accReasoning,
                status: accContent ? "completed" : "failed",
              });
              set({ streamError: msg ?? "生成失败，请重试" });
            }
          },
        },
      );
    } catch {
      applyNow({ content: accContent, status: "failed" });
      set({ streamError: "网络异常，请重试" });
    } finally {
      flush.cancel();
      controller = null;
      // 若期间已切到别的会话，别用旧流的结果覆盖新会话的状态。
      if (get().activeId === activeId) {
        set({ streaming: false, searching: false });
      }
      try {
        const rows = await listConversations();
        const sorted = rows.slice().sort((a, b) => b.updated_at.localeCompare(a.updated_at));
        set({ conversations: sorted });
      } catch {
        /* 忽略刷新失败 */
      }
    }
  },

  stop: () => {
    controller?.abort();
  },

  reset: () => {
    controller?.abort();
    controller = null;
    set({
      conversations: [],
      activeId: null,
      messages: [],
      streaming: false,
      searching: false,
      streamError: null,
      loading: false,
    });
  },
}));

// 供 auth store 登出时调用，避免循环依赖
(window as unknown as { __dsChatReset?: () => void }).__dsChatReset = () => {
  useChatStore.getState().reset();
};
