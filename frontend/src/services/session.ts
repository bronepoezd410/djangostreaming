import { useSyncExternalStore } from "react";
import { jwtDecode } from "jwt-decode";

const changed = "streamkipu:session";
function subscribe(notify: () => void) {
  window.addEventListener(changed, notify);
  window.addEventListener("storage", notify);
  return () => {
    window.removeEventListener(changed, notify);
    window.removeEventListener("storage", notify);
  };
}

export const accessToken = () => localStorage.getItem("access");
const username = () => localStorage.getItem("username") || "";

export function storeAccess(token: string, name?: string) {
  localStorage.removeItem("refresh");
  if (name !== undefined) localStorage.setItem("username", name);
  localStorage.setItem("access", token);
  window.dispatchEvent(new Event(changed));
}

export function clearSession() {
  for (const key of ["access", "refresh", "username"]) localStorage.removeItem(key);
  window.dispatchEvent(new Event(changed));
}

export function identity(token: string | null) {
  if (!token) return null;
  try {
    const { user_id, exp } = jwtDecode<{ user_id: number; exp: number }>(token);
    return Number.isSafeInteger(user_id) && Number.isFinite(exp) ? { id: user_id, exp } : null;
  } catch {
    return null;
  }
}

// The decoded ID only controls the interface. Django authorizes every private operation.
export function useViewerId() {
  const token = useSyncExternalStore(subscribe, accessToken);
  return identity(token)?.id ?? null;
}

export function useUsername() {
  return useSyncExternalStore(subscribe, username);
}
