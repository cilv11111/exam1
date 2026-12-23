import { useState } from "react";
import { useChatStore } from "../stores/chat";
import type { Conversation } from "../types";

function ConversationItem({ conv, active }: { conv: Conversation; active: boolean }) {
  const selectConversation = useChatStore((s) => s.selectConversation);
  const rename = useChatStore((s) => s.rename);
  const remove = useChatStore((s) => s.remove);

  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(conv.title);

  const commit = async () => {
    const next = draft.trim();
    setEditing(false);
    if (!next || next === conv.title) {
      setDraft(conv.title);
      return;
    }
    try {
      await rename(conv.id, next);
    } catch {
      setDraft(conv.title);
    }
  };

  return (
    <div
      className={`group flex items-center gap-1 rounded-lg px-2 py-1.5 ${
        active ? "bg-[#23262e]" : "hover:bg-[#1b1e25]"
      }`}
    >
      {editing ? (
        <input
          autoFocus
          value={draft}
          maxLength={100}
          onChange={(e) => setDraft(e.target.value)}
          onBlur={commit}
          onKeyDown={(e) => {
            if (e.key === "Enter") void commit();
            if (e.key === "Escape") {
              setDraft(conv.title);
              setEditing(false);
            }
          }}
          className="min-w-0 flex-1 rounded border border-[#4f6ef7] bg-[#0f1115] px-1.5 py-1 text-[13px] text-white outline-none"
        />
      ) : (
        <button
          type="button"
          onClick={() => void selectConversation(conv.id)}
          title={conv.title}
          className={`min-w-0 flex-1 truncate text-left text-[13px] ${
            active ? "text-white" : "text-neutral-300"
          }`}
        >
          {conv.title}
        </button>
      )}
      {!editing && (
        <div className="flex shrink-0 gap-0.5 opacity-0 transition group-hover:opacity-100">
          <button
            type="button"
            title="重命名"
            onClick={() => {
              setDraft(conv.title);
              setEditing(true);
            }}
            className="rounded p-1 text-neutral-500 hover:bg-[#2c3038] hover:text-neutral-200"
          >
            ✎
          </button>
          <button
            type="button"
            title="删除"
            onClick={() => {
              if (window.confirm("删除后不可恢复，确定？")) void remove(conv.id);
            }}
            className="rounded p-1 text-neutral-500 hover:bg-[#2c3038] hover:text-red-400"
          >
            🗑
          </button>
        </div>
      )}
    </div>
  );
}

export default function Sidebar() {
  const conversations = useChatStore((s) => s.conversations);
  const activeId = useChatStore((s) => s.activeId);
  const newConversation = useChatStore((s) => s.newConversation);

  return (
    <aside className="flex h-full w-[260px] shrink-0 flex-col border-r border-[#23262e] bg-[#12141a]">
      <div className="p-3">
        <button
          type="button"
          onClick={() => void newConversation()}
          className="w-full rounded-lg border border-[#2c3038] py-2 text-sm text-neutral-200 transition hover:border-[#4f6ef7] hover:text-white"
        >
          ＋ 新对话
        </button>
      </div>
      <div className="flex-1 overflow-y-auto px-2 pb-3">
        {conversations.length === 0 ? (
          <p className="px-2 py-4 text-center text-xs text-neutral-600">还没有会话</p>
        ) : (
          conversations.map((c) => (
            <ConversationItem key={c.id} conv={c} active={c.id === activeId} />
          ))
        )}
      </div>
    </aside>
  );
}
