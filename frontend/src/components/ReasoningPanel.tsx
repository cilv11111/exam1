interface Props {
  content: string;
  streaming: boolean;
}

export default function ReasoningPanel({ content, streaming }: Props) {
  if (!content) return null;
  return (
    <details
      open={streaming}
      className="mb-3 rounded-lg border border-[#23262e] bg-[#141720] px-3 py-2"
    >
      <summary className="cursor-pointer select-none text-xs text-neutral-400">
        思考过程
        {streaming && <span className="ml-2 text-[#7f9cf5]">思考中…</span>}
      </summary>
      <div className="mt-2 whitespace-pre-wrap break-words text-[13px] leading-6 text-neutral-400">
        {content}
      </div>
    </details>
  );
}
