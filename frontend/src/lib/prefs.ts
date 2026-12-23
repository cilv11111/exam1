import type { ModelId, Prefs } from "../types";

const MODEL_KEY = "ds_model";
const THINKING_KEY = "ds_thinking";
const WEB_KEY = "ds_websearch";

const MODELS: ModelId[] = ["deepseek-flash", "deepseek-v4-pro"];

function read(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

function write(key: string, value: string): void {
  try {
    localStorage.setItem(key, value);
  } catch {
    /* 忽略 */
  }
}

export function loadPrefs(): Prefs {
  const rawModel = read(MODEL_KEY) as ModelId | null;
  const model: ModelId = rawModel && MODELS.includes(rawModel) ? rawModel : "deepseek-flash";
  return {
    model,
    thinking: read(THINKING_KEY) === "1",
    webSearch: read(WEB_KEY) === "1",
  };
}

export function savePrefs(prefs: Prefs): void {
  write(MODEL_KEY, prefs.model);
  write(THINKING_KEY, prefs.thinking ? "1" : "0");
  write(WEB_KEY, prefs.webSearch ? "1" : "0");
}

export const MODEL_LABELS: Record<ModelId, string> = {
  "deepseek-flash": "Flash",
  "deepseek-v4-pro": "V4 Pro",
};
