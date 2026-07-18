import { create } from "zustand";
import { authApi } from "@/lib/api";

interface User {
  id: number;
  email: string;
  full_name: string;
  role: string;
}

interface AuthState {
  user: User | null;
  token: string | null;
  hasHydrated: boolean;
  isLoading: boolean;
  hydrate: () => void;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, fullName: string, password: string) => Promise<void>;
  logout: () => void;
  fetchMe: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  token: null,
  hasHydrated: false,
  isLoading: false,

  hydrate: () => {
    if (typeof window === "undefined") {
      return;
    }

    const token = localStorage.getItem("agri_token");
    set({
      token,
      hasHydrated: true,
    });
  },

  login: async (email, password) => {
    set({ isLoading: true });
    try {
      const res = await authApi.login(email, password);
      const token = res.data.access_token;
      localStorage.setItem("agri_token", token);
      set({ token });
      const me = await authApi.me();
      set({ user: me.data });
    } finally {
      set({ isLoading: false });
    }
  },

  register: async (email, fullName, password) => {
    set({ isLoading: true });
    try {
      await authApi.register({ email, full_name: fullName, password });
    } finally {
      set({ isLoading: false });
    }
  },

  logout: () => {
    localStorage.removeItem("agri_token");
    set({ user: null, token: null, hasHydrated: true });
    window.location.href = "/auth/login";
  },

  fetchMe: async () => {
    try {
      const res = await authApi.me();
      set({ user: res.data });
    } catch {
      set({ user: null, token: null });
    }
  },
}));
