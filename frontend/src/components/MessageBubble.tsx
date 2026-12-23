import Citations from "./Citations";
import ReasoningPanel from "./ReasoningPanel";
import SafeMarkdown from "./SafeMarkdown";
import type { Message } from "../types";

export default function MessageBubble({ message }: { message: Message }) {
  const isUser = message.role === "user";

  if (isUser) {
    return (
      <div className="flex justify-end">
        <div className="max-w-[78%] rounded-2xl rounded-br-sm bg-[#23262e] px-4 py-2.5 text-[15px] leading-7 whitespace-pre-wrap break-words text-neutral-100">
          {message.content}
        </div>
      </div>
    );
  }

  const streaming = message.status === "streaming";
  const empty = !message.content;

  return (
    <div className="flex justify-start">
      <div className="max-w-[85%]">
        <ReasoningPanel
          content={message.reasoning_content ?? ""}
          streaming={streaming && !message.content}
        />
        {message.content ? (
          <SafeMarkdown source={message.content} />
        ) : streaming ? (
          <p className="text-[15px] text-neutral-500">
            <span className="inline-block animate-pulse">●</span> 正在生成…
          </p>
        ) : null}
        {message.status === "aborted" && (
          <p className="mt-1 text-xs text-neutral-500">已停止生成</p>
        )}
        {message.status === "failed" && (
          <p className="mt-1 text-xs text-red-400">生成失败</p>
        )}
        {!streaming && !empty && <Citations items={message.citations} />}
      </div>
    </div>
  );
}
