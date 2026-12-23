import ReactMarkdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { oneDark } from "react-syntax-highlighter/dist/esm/styles/prism";

interface Props {
  source: string;
}

const components: Components = {
  a: ({ href, children }) => (
    <a
      href={href}
      target="_blank"
      rel="noreferrer"
      className="text-[#7f9cf5] underline underline-offset-2"
    >
      {children}
    </a>
  ),
  code: ({ className, children }) => {
    const match = /language-(\w+)/.exec(className ?? "");
    const text = String(children ?? "").replace(/\n$/, "");
    if (match) {
      return (
        <SyntaxHighlighter
          style={oneDark}
          language={match[1]}
          PreTag="div"
          customStyle={{ margin: "0.75rem 0", borderRadius: "0.5rem", fontSize: "13px" }}
        >
          {text}
        </SyntaxHighlighter>
      );
    }
    return (
      <code className="rounded bg-[#23262e] px-1.5 py-0.5 text-[13px] text-[#f0b6c0]">
        {children}
      </code>
    );
  },
  p: ({ children }) => <p className="my-2 whitespace-pre-wrap">{children}</p>,
  ul: ({ children }) => <ul className="my-2 list-disc pl-5">{children}</ul>,
  ol: ({ children }) => <ol className="my-2 list-decimal pl-5">{children}</ol>,
  table: ({ children }) => (
    <div className="my-3 overflow-x-auto">
      <table className="w-full border-collapse text-sm">{children}</table>
    </div>
  ),
  th: ({ children }) => (
    <th className="border border-[#2c3038] bg-[#1b1e25] px-2 py-1 text-left">{children}</th>
  ),
  td: ({ children }) => <td className="border border-[#2c3038] px-2 py-1">{children}</td>,
};

export default function Markdown({ source }: Props) {
  return (
    <div className="text-[15px] leading-7 text-neutral-200">
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
        {source}
      </ReactMarkdown>
    </div>
  );
}
