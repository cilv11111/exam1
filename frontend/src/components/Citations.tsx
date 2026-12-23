import type { Citation } from "../types";

function hostname(url?: string): string {
  if (!url) return "";
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return url;
  }
}

export default function Citations({ items }: { items: Citation[] | null }) {
  if (!items || items.length === 0) return null;
  return (
    <div className="mt-3 rounded-lg border border-[#23262e] bg-[#141720] px-3 py-2">
      <p className="mb-1 text-xs text-neutral-500">参考来源</p>
      <ol className="space-y-0.5">
        {items.map((c, i) => (
          <li key={`${c.url ?? i}`} className="text-[12px] leading-5">
            <span className="mr-1 text-neutral-500">{i + 1}.</span>
            <a
              href={c.url}
              target="_blank"
              rel="noreferrer"
              className="text-[#7f9cf5] hover:underline"
            >
              {c.title || c.url}
            </a>
            {c.url && <span className="ml-1 text-neutral-600">— {hostname(c.url)}</span>}
          </li>
        ))}
      </ol>
    </div>
  );
}
