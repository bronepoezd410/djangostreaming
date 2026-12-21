import axios from "axios";
import { login, register } from "./auth";

jest.mock("axios", () => ({ post: jest.fn() }));
jest.mock("../config", () => ({ API_ORIGIN: "http://localhost:8000", LOCAL_DEMO: true }));

test("local browser sessions can register and sign in without Google", async () => {
  const post = axios.post as jest.Mock;
  post.mockResolvedValue({ data: { access: "demo" } });
  await register("test", "test@example.invalid", "demo", "demo");
  await login("test", "demo");
  expect(post).toHaveBeenCalledTimes(2);
  for (const [, body, options] of post.mock.calls) {
    expect(body.browser_session).toBe(true);
    expect(body.recaptcha_token).toBeUndefined();
    expect(options.withCredentials).toBe(true);
  }
  localStorage.clear();
});
