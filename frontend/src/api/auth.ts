import { apiFetch } from "./http";

export interface TokenResponse {
  access_token: string;
  token_type: string;
  username: string;
}

export interface MeResponse {
  id: number;
  username: string;
}

export function register(username: string, password: string): Promise<TokenResponse> {
  return apiFetch<TokenResponse>("/auth/register", {
    method: "POST",
    body: JSON.stringify({ username, password }),
    auth: false,
  });
}

export function login(username: string, password: string): Promise<TokenResponse> {
  return apiFetch<TokenResponse>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ username, password }),
    auth: false,
  });
}

export function me(): Promise<MeResponse> {
  return apiFetch<MeResponse>("/auth/me");
}
