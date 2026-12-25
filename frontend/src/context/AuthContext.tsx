import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import {
  AUTH_TOKEN_KEY,
  fetchMe,
  loginUser,
  registerOrg,
  type LoginPayload,
  type Organisation,
  type RegisterOrgPayload,
  type User,
} from "../lib/api";

interface AuthContextValue {
  user: User | null;
  organisation: Organisation | null;
  token: string | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (payload: LoginPayload) => Promise<void>;
  register: (payload: RegisterOrgPayload) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() =>
    localStorage.getItem(AUTH_TOKEN_KEY)
  );
  const [user, setUser] = useState<User | null>(null);
  const [organisation, setOrganisation] = useState<Organisation | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(() =>
    Boolean(localStorage.getItem(AUTH_TOKEN_KEY))
  );

  const clearSession = useCallback(() => {
    localStorage.removeItem(AUTH_TOKEN_KEY);
    setToken(null);
    setUser(null);
    setOrganisation(null);
  }, []);

  useEffect(() => {
    if (!token) {
      setIsLoading(false);
      return;
    }

    let active = true;
    setIsLoading(true);
    fetchMe()
      .then((data) => {
        if (active) {
          setUser(data.user);
          setOrganisation(data.organisation);
        }
      })
      .catch(() => {
        if (active) {
          clearSession();
        }
      })
      .finally(() => {
        if (active) {
          setIsLoading(false);
        }
      });

    return () => {
      active = false;
    };
  }, [token, clearSession]);

  const login = useCallback(async (payload: LoginPayload) => {
    const data = await loginUser(payload);
    localStorage.setItem(AUTH_TOKEN_KEY, data.access_token);
    setToken(data.access_token);
    setUser(data.user);
    setOrganisation(data.organisation);
  }, []);

  const register = useCallback(async (payload: RegisterOrgPayload) => {
    const data = await registerOrg(payload);
    localStorage.setItem(AUTH_TOKEN_KEY, data.access_token);
    setToken(data.access_token);
    setUser(data.user);
    setOrganisation(data.organisation);
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      organisation,
      token,
      isLoading,
      isAuthenticated: Boolean(token && user),
      login,
      register,
      logout: clearSession,
    }),
    [user, organisation, token, isLoading, login, register, clearSession]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return ctx;
}
