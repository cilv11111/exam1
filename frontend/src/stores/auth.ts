import { create } from "zustand";
import { me } from "../api/auth";
import { getToken, setToken } from "../api/http";
import type { TokenResponse } from "../api/auth";

interface AuthState {
  ready: boolean;
  token: string | null;
  username: string | null;
  hydrate: () => Promise<void>;
  signIn: (r: TokenResponse) => void;
  signOut: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  ready: false,
  token: getToken(),
  username: null,

  hydrate: async () => {
    const token = getToken();
    if (!token) {
      set({ ready: true, token: null, username: null });
      return;
    }
    try {
      const user = await me();
      set({ ready: true, token, username: user.username });
    } catch {
      setToken(null);
      set({ ready: true, token: null, username: null });
    }
  },

  signIn: (r) => {
    setToken(r.access_token);
    set({ token: r.access_token, username: r.username, ready: true });
  },

  signOut: () => {
    setToken(null);
    set({ token: null, username: null, ready: true });
    const chat = (window as unknown as { __dsChatReset?: () => void }).__dsChatReset;
    chat?.();
  },
}));
