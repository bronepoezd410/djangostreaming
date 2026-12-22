import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import HelpPage from "./HelpPage";
import { request } from "../services/api";
import { useViewerId } from "../services/session";

jest.mock("../services/api", () => ({ request: jest.fn() }));
jest.mock("../services/session", () => ({ useViewerId: jest.fn(), useUsername: () => "viewer" }));
jest.mock("../services/auth", () => ({ logout: jest.fn() }));

beforeEach(() => {
  window.scrollTo = jest.fn();
  (useViewerId as jest.Mock).mockReturnValue(5);
});

test("guest sees instructions without sending a question", () => {
  (useViewerId as jest.Mock).mockReturnValue(null);
  render(<MemoryRouter><HelpPage /></MemoryRouter>);
  expect(screen.queryByRole("textbox")).toBeNull();
  expect(screen.getByText("Найти фильм в каталоге")).toHaveAttribute("href", "/#search");
  expect(request).not.toHaveBeenCalled();
});

test("shows reviewed answer and clears it when account changes", async () => {
  (request as jest.Mock).mockResolvedValue({ answer: { title: "История", text: "Нажмите «Убрать».",
    url: "/profile" }, related: ["Как войти?"], fallback: true });
  const { rerender } = render(<MemoryRouter><HelpPage /></MemoryRouter>);
  fireEvent.click(screen.getByText("Как убрать фильм из истории?"));
  expect(await screen.findByText("Открыть профиль")).toHaveAttribute("href", "/profile");
  expect(screen.getByText(/ключевые слова/)).toBeInTheDocument();
  expect(request).toHaveBeenCalledWith("post", "/api/rag/assistant/",
    { query: "Как убрать фильм из истории?" }, expect.anything(), 5);
  (useViewerId as jest.Mock).mockReturnValue(6);
  rerender(<MemoryRouter><HelpPage /></MemoryRouter>);
  expect(screen.queryByText("Открыть профиль")).toBeNull();
  expect(screen.getByRole("textbox")).toHaveValue("");
});

test("handles unrelated questions and request failures", async () => {
  (request as jest.Mock).mockResolvedValueOnce({ answer: null, related: [], fallback: false })
    .mockRejectedValueOnce(new Error());
  render(<MemoryRouter><HelpPage /></MemoryRouter>);
  fireEvent.change(screen.getByRole("textbox"), { target: { value: "Погода?" } });
  fireEvent.click(screen.getByText("Спросить"));
  expect(await screen.findByText(/нет точного ответа/)).toBeInTheDocument();
  fireEvent.click(screen.getByText("Спросить"));
  expect(await screen.findByText(/Не удалось получить/)).toBeInTheDocument();
});
