import { createContext, useContext, useState, ReactNode } from "react";

interface AuthState {
  token: string | null;
  isDemo: boolean;
  email: string | null;
  setDemoMode: () => void;
  setSession: (token: string, email: string) => void;
  logout: () => void;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem("rag_token"));
  const [isDemo, setIsDemo] = useState<boolean>(() => localStorage.getItem("rag_demo") === "true");
  const [email, setEmail] = useState<string | null>(() => localStorage.getItem("rag_email"));

  const setDemoMode = () => {
    localStorage.removeItem("rag_token");
    localStorage.removeItem("rag_email");
    localStorage.setItem("rag_demo", "true");
    setToken(null);
    setEmail(null);
    setIsDemo(true);
  };

  const setSession = (newToken: string, userEmail: string) => {
    localStorage.setItem("rag_token", newToken);
    localStorage.setItem("rag_email", userEmail);
    localStorage.removeItem("rag_demo");
    setToken(newToken);
    setEmail(userEmail);
    setIsDemo(false);
  };

  const logout = () => {
    localStorage.removeItem("rag_token");
    localStorage.removeItem("rag_email");
    localStorage.removeItem("rag_demo");
    setToken(null);
    setEmail(null);
    setIsDemo(false);
  };

  return (
    <AuthContext.Provider value={{ token, isDemo, email, setDemoMode, setSession, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
