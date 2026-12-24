import { apiFetch } from "./http";
import type { Conversation, Message } from "../types";

export function listConversations(): Promise<Conversation[]> {
  return apiFetch<Conversation[]>("/conversations");
}

export function createConversation(): Promise<Conversation> {
  return apiFetch<Conversation>("/conversations", { method: "POST" });
}

export function renameConversation(id: number, title: string): Promise<Conversation> {
  return apiFetch<Conversation>(`/conversations/${id}`, {
    method: "PATCH",
    body: JSON.stringify({ title }),
  });
}

export function removeConversation(id: number): Promise<void> {
  return apiFetch<void>(`/conversations/${id}`, { method: "DELETE" });
}

export function listMessages(id: number): Promise<Message[]> {
  return apiFetch<Message[]>(`/conversations/${id}/messages`);
}
