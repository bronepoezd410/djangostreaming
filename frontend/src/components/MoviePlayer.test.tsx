import { fireEvent, render, screen } from "@testing-library/react";
import MoviePlayer from "./MoviePlayer";
jest.mock("../services/api", () => ({ request: async () => ({ position: 0, duration: 0, revision: 0 }) }));

jest.mock("../config", () => ({ API_ORIGIN: "http://localhost:8000" }));
jest.mock("../services/auth", () => ({ activeToken: async () => "test-access" }));

const originalFetch = window.fetch;
const videoUrl = "http://localhost:8000/api/films/4/video/";

afterEach(() => {
  window.fetch = originalFetch;
  jest.restoreAllMocks();
});

test("rejects foreign video origins before sending credentials", async () => {
  window.fetch = jest.fn();
  render(<MoviePlayer filmId={4} viewer={7} videoUrl="https://other.invalid/video" />);
  expect(await screen.findByText(/Не удалось подключиться/)).toBeInTheDocument();
  expect(window.fetch).not.toHaveBeenCalled();
  expect(screen.queryByLabelText("Видеоплеер")).toBeNull();
});

test("each retry requires successful authorization and a watermark", async () => {
  jest.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue(null);
  window.fetch = jest.fn()
    .mockResolvedValueOnce({ ok: false, status: 403 })
    .mockResolvedValueOnce({ ok: true, headers: { get: () => null } })
    .mockResolvedValueOnce({ ok: true, headers: { get: () => "viewer" } });
  render(<MoviePlayer filmId={4} viewer={7} videoUrl={videoUrl} />);
  expect(await screen.findByText(/Не удалось открыть/)).toBeInTheDocument();
  expect(screen.queryByLabelText("Видеоплеер")).toBeNull();
  fireEvent.click(screen.getByText("Повторить"));
  expect(await screen.findByText(/водяной знак/)).toBeInTheDocument();
  expect(screen.queryByLabelText("Видеоплеер")).toBeNull();
  fireEvent.click(screen.getByText("Повторить"));
  expect(await screen.findByLabelText("Видеоплеер")).toHaveAttribute("src", videoUrl);
  expect(window.fetch).toHaveBeenCalledTimes(3);
  expect(window.fetch).toHaveBeenLastCalledWith(videoUrl, expect.objectContaining({
    method: "HEAD", credentials: "include", redirect: "error",
    headers: { Authorization: "Bearer test-access" },
  }));
});
