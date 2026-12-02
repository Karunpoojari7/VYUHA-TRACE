import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { authApi } from "../api/auth";
import { clearTokens, getRefreshToken, refreshAccessToken } from "../api/client";
import type { UserResponse } from "../api/types";

interface AuthContextValue {
  user: UserResponse | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, username: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<UserResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const refreshUser = useCallback(async () => {
    try {
      const me = await authApi.me();
      setUser(me);
    } catch {
      setUser(null);
    }
  }, []);

  useEffect(() => {
    let active = true;
    async function bootstrap() {
      if (getRefreshToken()) {
        const access = await refreshAccessToken();
        if (access && active) {
          try {
            const me = await authApi.me();
            if (active) setUser(me);
          } catch {
            clearTokens();
          }
        }
      }
      if (active) setIsLoading(false);
    }
    bootstrap();
    return () => {
      active = false;
    };
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    await authApi.login({ email, password });
    const me = await authApi.me();
    setUser(me);
  }, []);

  const register = useCallback(async (email: string, username: string, password: string) => {
    await authApi.register({ email, username, password });
  }, []);

  const logout = useCallback(async () => {
    await authApi.logout();
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider value={{ user, isLoading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
