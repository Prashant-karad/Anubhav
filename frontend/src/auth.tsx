import { createContext, useContext, useState, type ReactNode } from "react";
import { setApiUser } from "./api/client";
import type { User } from "./api/types";

// Demo sign-in: the chosen user is remembered on this phone. Real login (Cognito) would replace
// this file only; every screen just asks for the current user.
interface Auth {
  user: User | null;
  signIn: (u: User) => void;
  signOut: () => void;
}
const Ctx = createContext<Auth | null>(null);

const KEY = "anubhav.user";

function load(): User | null {
  try {
    const raw = localStorage.getItem(KEY);
    const user = raw ? (JSON.parse(raw) as User) : null;
    setApiUser(user?.id ?? null);
    return user;
  } catch {
    return null;
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(load);
  const value: Auth = {
    user,
    signIn: (u) => {
      localStorage.setItem(KEY, JSON.stringify(u));
      setApiUser(u.id);
      setUser(u);
    },
    signOut: () => {
      localStorage.removeItem(KEY);
      navigator.serviceWorker?.controller?.postMessage("clear-data");
      setApiUser(null);
      setUser(null);
    },
  };
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAuth(): Auth {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
