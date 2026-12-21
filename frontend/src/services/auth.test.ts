import axios from "axios";
import { login, refreshToken, register } from "./auth";

jest.mock("axios", () => ({ post: jest.fn(), isAxiosError: jest.fn() }));
jest.mock("../config", () => ({ API_ORIGIN: "http://localhost:8000", SITE_KEY: "test" }));

const post = axios.post as jest.Mock;

beforeEach(() => {
  localStorage.clear();
  jest.clearAllMocks();
  window.grecaptcha = {
    ready: (callback) => callback(),
    execute: jest.fn().mockResolvedValue("captcha"),
  };
  post.mockResolvedValue({ data: { access: "access-test" } });
});

test("login requests a cookie session and clears legacy refresh storage", async () => {
  localStorage.setItem("refresh", "legacy");
  await login("viewer", "demo");
  expect(post).toHaveBeenCalledWith(
    "http://localhost:8000/api/token/",
    expect.objectContaining({ browser_session: true, recaptcha_token: "captcha" }),
    expect.objectContaining({ withCredentials: true })
  );
  expect(window.grecaptcha.execute).toHaveBeenCalledTimes(1);
  expect(localStorage.getItem("refresh")).toBeNull();
  expect(localStorage.getItem("access")).toBe("access-test");
});

test("registration requests a distinct captcha action", async () => {
  await register("viewer", "demo@example.org", "demo", "demo");
  expect(window.grecaptcha.execute).toHaveBeenCalledWith("test", { action: "register" });
});

test("parallel refresh requests share one call and cannot undo local logout", async () => {
  localStorage.setItem("access", "old");
  const a = refreshToken();
  const b = refreshToken();
  localStorage.clear();
  expect(await Promise.all([a, b])).toEqual([null, null]);
  expect(post).toHaveBeenCalledTimes(1);
  expect(localStorage.getItem("access")).toBeNull();
});
