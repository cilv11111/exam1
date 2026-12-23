import { useEffect } from "react";
import MessageList from "../components/MessageList";
import Sidebar from "../components/Sidebar";
import Composer from "../components/Composer";
import { useAuthStore } from "../stores/auth";
import { useChatStore } from "../stores/chat";

export default function ChatPage() {
  const username = useAuthStore((s) => s.username);
  const signOut = useAuthStore((s) => s.signOut);
  const loadConversations = useChatStore((s) => s.loadConversations);
  const messages = useChatStore((s) => s.messages);
  const loading = useChatStore((s) => s.loading);
  const activeId = useChatStore((s) => s.activeId);

  useEffect(() => {
    void loadConversations();
  }, [loadConversations]);

  return (
    <div className="flex h-full">
      <Sidebar />
      <main className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-[#23262e] px-4 py-2.5">
          <span className="text-sm text-neutral-400">
            {activeId === null ? "未选择会话" : "对话中"}
          </span>
          <div className="flex items-center gap-3">
            <span className="text-xs text-neutral-500">{username ?? ""}</span>
            <button
              type="button"
              onClick={signOut}
              className="rounded-md px-2 py-1 text-xs text-neutral-400 hover:bg-[#23262e] hover:text-neutral-200"
            >
              退出登录
            </button>
          </div>
        </header>

        <MessageList messages={messages} loading={loading} />
        <Composer />
      </main>
    </div>
  );
}
