import { MODEL_LABELS } from "../lib/prefs";
import type { ModelId } from "../types";

const MODELS: ModelId[] = ["deepseek-flash", "deepseek-v4-pro"];

interface Props {
  value: ModelId;
  onChange: (m: ModelId) => void;
}

export default function ModelPicker({ value, onChange }: Props) {
  return (
    <select
      value={value}
      onChange={(e) => onChange(e.target.value as ModelId)}
      className="cursor-pointer rounded-lg border border-[#2c3038] bg-[#161920] px-2 py-1 text-xs text-neutral-200 outline-none hover:border-[#3a3f4b]"
    >
      {MODELS.map((m) => (
        <option key={m} value={m}>
          {MODEL_LABELS[m]}
        </option>
      ))}
    </select>
  );
}
