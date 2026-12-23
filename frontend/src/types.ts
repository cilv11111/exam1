export type Role = "user" | "assistant";

export interface Citation {
  title?: string;
  url?: string;
}

export interface Conversation {
  id: number;
  title: string;
  updated_at: string;
}

export interface Message {
  id: number;
  role: Role;
  content: string;
  reasoning_content: string | null;
  citations: Citation[] | null;
  model: string | null;
  thinking: boolean | null;
  web_search: boolean | null;
  status: "streaming" | "completed" | "aborted" | "failed";
  created_at: string;
}

export type ModelId = "deepseek-flash" | "deepseek-v4-pro";

export interface Prefs {
  model: ModelId;
  thinking: boolean;
  webSearch: boolean;
}
