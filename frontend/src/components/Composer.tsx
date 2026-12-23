import { useEffect, useRef, useState } from "react";
import ModelPicker from "./ModelPicker";
import TogglePill from "./TogglePill";
import { loadPrefs, savePrefs } from "../lib/prefs";
import { useChatStore } from "../stores/chat";
import type { Prefs } from "../types";

export default function Composer() {
  const send = useChatStore((s) => s.send);
  const stop = useChatStore((s) => s.stop);
  const streaming = useChatStore((s) => s.streaming);
  const searching = useChatStore((s) => s.searching);
  const streamError = useChatStore((s) => s.streamError);

  const [text, setText] = useState("");
  const [prefs, setPrefs] = useState<Prefs>(() => loadPrefs());
  const areaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    savePrefs(prefs);
  }, [prefs]);

  useEffect(() => {
    const el = areaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 200)}px`;
  }, [text]);

  const submit = () => {
    const value = text.trim();
    if (!value || streaming) return;
    setText("");
    void send(value, {
      model: prefs.model,
      thinking: prefs.thinking,
      webSearch: prefs.webSearch,
    });
  };

  return (
    <div className="border-t border-[#23262e] bg-[#0f1115] px-4 py-3">
      <div className="mx-auto max-w-3xl">
        {searching && <p className="mb-2 text-xs text-[#9db4ff]">正在联网搜索…</p>}
        {streamError && (
          <p className="mb-2 rounded-lg bg-red-500/10 px-3 py-1.5 text-xs text-red-400">
            {streamError}
          </p>
        )}

        <div className="rounded-2xl border border-[#23262e] bg-[#161920] p-2 focus-within:border-[#4f6ef7]">
          <textarea
            ref={areaRef}
            value={text}
            rows={1}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                e.preventDefault();
                submit();
              }
            }}
            placeholder="给 DeepSeek 发送消息…（Enter 发送，Shift+Enter 换行）"
            className="max-h-[200px] w-full resize-none bg-transparent px-2 py-1.5 text-[15px] leading-6 text-neutral-100 outline-none placeholder:text-neutral-600"
          />

          <div className="flex items-center justify-between gap-2 px-1 pb-0.5">
            <div className="flex items-center gap-1.5">
              <TogglePill
                on={prefs.webSearch}
                label="联网搜索"
                icon="🌐"
                onClick={() => setPrefs((p) => ({ ...p, webSearch: !p.webSearch }))}
              />
              <TogglePill
                on={prefs.thinking}
                label="深度思考"
                icon="🧠"
                onClick={() => setPrefs((p) => ({ ...p, thinking: !p.thinking }))}
              />
              <ModelPicker
                value={prefs.model}
                onChange={(model) => setPrefs((p) => ({ ...p, model }))}
              />
            </div>

            {streaming ? (
              <button
                type="button"
                onClick={stop}
                className="rounded-lg border border-[#2c3038] px-3 py-1.5 text-xs text-neutral-300 hover:border-red-500 hover:text-red-400"
              >
                停止
              </button>
            ) : (
              <button
                type="button"
                onClick={submit}
                disabled={!text.trim()}
                className="rounded-lg bg-[#4f6ef7] px-3 py-1.5 text-xs font-medium text-white transition hover:bg-[#4563e0] disabled:cursor-not-allowed disabled:opacity-40"
              >
                发送 ➤
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
