import axios from "axios";
import { API_ORIGIN, SITE_KEY } from "../config";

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

async function authenticate(action: "login" | "register", fields: Record<string, string>) {
  try {
    if (!window.grecaptcha || !SITE_KEY) throw new Error("reCAPTCHA недоступна.");
    const token = await new Promise<string>((resolve, reject) => {
      window.grecaptcha.ready(() => {
        window.grecaptcha.execute(SITE_KEY, { action }).then(resolve, reject);
      });
    });
    const path = action === "login" ? "token/" : "register/";
    const { data } = await axios.post(API_URL + path, {
      ...fields, recaptcha_token: token, browser_session: true,
    }, options);
    localStorage.removeItem("refresh");
    localStorage.setItem("access", data.access);
    localStorage.setItem("username", fields.username);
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

let pending: Promise<string | null> | undefined;

export function refreshToken(): Promise<string | null> {
  const previous = localStorage.getItem("access");
  if (!previous) return Promise.resolve(null);
  if (!pending) {
    pending = axios.post(API_URL + "token/refresh/", { browser_session: true }, options)
      .then(({ data }) => {
        if (previous !== localStorage.getItem("access")) return null;
        localStorage.setItem("access", data.access);
        return data.access;
      })
      .finally(() => { pending = undefined; });
  }
  return pending;
}
