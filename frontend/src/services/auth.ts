import axios from "axios";
import { API_ORIGIN, SITE_KEY, LOCAL_DEMO } from "../config";

import { accessToken, identity, storeAccess, clearSession } from "./session";

const API_URL = `${API_ORIGIN}/api/`;
const options = { withCredentials: true, timeout: 15000 };

declare global {
  interface Window {
    grecaptcha: {
      ready(callback: () => void): void;
      execute(key: string, options: { action: string }): Promise<string>;
    };
  }
}

function captchaToken(action: string) {
  if (!window.grecaptcha || !SITE_KEY) throw new Error("reCAPTCHA недоступна.");
  return new Promise<string>((resolve, reject) => {
    const timer = window.setTimeout(() => reject(new Error("reCAPTCHA timeout")), 15000);
    window.grecaptcha.ready(() => {
      Promise.resolve().then(() => window.grecaptcha.execute(SITE_KEY, { action }))
        .then(resolve, reject).finally(() => window.clearTimeout(timer));
    });
  });
}

async function authenticate(action: "login" | "register", fields: Record<string, string>) {
  try {
    const token = LOCAL_DEMO ? undefined : await captchaToken(action);
    const path = action === "login" ? "token/" : "register/";
    const { data } = await axios.post(API_URL + path, {
      ...fields, recaptcha_token: token, browser_session: true,
    }, options);
    storeAccess(data.access, fields.username);
    return data;
  } catch (failure) {
    const response = axios.isAxiosError(failure) ? failure.response : undefined;
    throw Object.assign(new Error("Не удалось выполнить авторизацию."), {
      status: response?.status,
      data: response?.data || { error: "Проверьте соединение и повторите попытку." },
    });
  }
}

export const login = (username: string, password: string) =>
  authenticate("login", { username, password });

export const register = (username: string, email: string, password: string, password2: string) =>
  authenticate("register", { username, email, password, password2 });

let pending: { token: string; request: Promise<string | null> } | undefined;

export function refreshToken(): Promise<string | null> {
  const previous = accessToken();
  if (!previous) return Promise.resolve(null);
  if (pending?.token === previous) return pending.request;
  const request = axios.post<{ access: string }>(API_URL + "token/refresh/", { browser_session: true }, options)
    .then(({ data }) => {
      if (previous !== accessToken()) return null;
      storeAccess(data.access);
      return data.access;
    })
    .catch(error => {
      if (previous === accessToken() && axios.isAxiosError(error) && error.response?.status === 401) {
        clearSession();
      }
      throw error;
    })
    .finally(() => { if (pending?.token === previous) pending = undefined; });
  pending = { token: previous, request };
  return request;
}

export async function activeToken() {
  const token = accessToken();
  if (!token) return null;
  const viewer = identity(token);
  if (!viewer) {
    clearSession();
    return null;
  }
  return viewer.exp * 1000 <= Date.now() + 15000 ? refreshToken() : token;
}

export async function verifySession() {
  const token = accessToken();
  if (!token) return;
  if (!identity(token)) return clearSession();
  try {
    await axios.post(API_URL + "token/verify/", { token }, options);
  } catch (error) {
    if (accessToken() === token && axios.isAxiosError(error) && error.response?.status === 401) {
      await refreshToken();
    }
  }
}

export async function logout() {
  const refresh = localStorage.getItem("refresh");
  clearSession();
  await axios.post(API_URL + "token/logout/", refresh ? { refresh } : { browser_session: true },
    { withCredentials: true, timeout: 4000 });
}
