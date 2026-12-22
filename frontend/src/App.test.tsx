import React from "react";
import { fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import axios from "axios";
import App from "./App";

jest.mock("axios", () => ({ get: jest.fn() }));
jest.mock("./config", () => ({ API_ORIGIN: "http://localhost:8000", SITE_KEY: "" }));

beforeEach(() => {
  (axios.get as jest.Mock).mockImplementation((url: string) => Promise.resolve({
    data: url.endsWith("/genres/") ? [] : { count: 0, results: [], next: null },
  }));
});

test("guest can open login and receives a clear message without captcha configuration", async () => {
  render(<MemoryRouter><App /></MemoryRouter>);
  fireEvent.click(screen.getByRole("button", { name: "Войти" }));
  const password = await screen.findByPlaceholderText("Пароль");
  const form = screen.getByRole("dialog");
  fireEvent.change(screen.getByPlaceholderText("Имя пользователя"), { target: { value: "viewer" } });
  fireEvent.change(password, { target: { value: "test-password" } });
  fireEvent.click(within(form).getByRole("button", { name: "Войти" }));
  expect(await screen.findByText(/Проверка reCAPTCHA недоступна/)).toBeInTheDocument();
});

test("catalog shares its first request, loads more and resets filters", async () => {
  const mockGet = axios.get as jest.Mock;
  mockGet.mockClear();
  const card = (id: number) => ({
    id, title: `Movie ${id}`, image: null, genres: [], description: "Test", duration: 80, average_rating: null,
  });
  mockGet.mockImplementation((url: string, options) => {
    if (url.endsWith("/genres/")) return Promise.resolve({ data: [] });
    const { page, search } = options.params;
    const data = search ? { results: [], count: 0, next: null }
      : { results: [card(page)], count: 2, next: page === 1 ? "next" : null };
    return Promise.resolve({ data });
  });
  render(<MemoryRouter><App /></MemoryRouter>);
  const more = await screen.findByText(/Показать ещё/);
  expect(mockGet.mock.calls.filter(([url]) => url.endsWith("/films/"))).toHaveLength(1);
  fireEvent.click(more);
  expect(await screen.findByAltText("Movie 2")).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("Поиск по названию"), { target: { value: "unknown" } });
  fireEvent.click(screen.getByText("Применить фильтры"));
  expect(await screen.findByText("Фильмы не найдены")).toBeInTheDocument();
  fireEvent.click(screen.getByTitle("Очистить фильтры"));
  expect(await screen.findByText(/Показать ещё/)).toBeInTheDocument();
  expect(mockGet.mock.calls[mockGet.mock.calls.length - 1][1].params.duration__lte).toBeUndefined();
});

test("a shared search restores filters, Enter applies and Escape clears only the title", async () => {
  const get = axios.get as jest.Mock;
  get.mockImplementation((url: string) => Promise.resolve({
    data: url.endsWith("/genres/") ? [{ id: 1, name: "Drama" }] :
      { count: 0, results: [], next: null },
  }));
  render(<MemoryRouter initialEntries={["/?genre=Drama&minutes=90&q=Test"]}><App /></MemoryRouter>);
  expect(await screen.findByLabelText("Drama")).toBeChecked();
  const search = screen.getByLabelText("Поиск по названию");
  expect(search).toHaveValue("Test");
  fireEvent.change(search, { target: { value: "  Solaris " } });
  fireEvent.keyDown(search, { key: "Enter" });
  expect(await screen.findByText("Фильмы не найдены")).toBeInTheDocument();
  expect(get.mock.calls[get.mock.calls.length - 1][1].params).toMatchObject({
    genres: "Drama", duration__lte: 90, search: "Solaris",
  });
  fireEvent.keyDown(search, { key: "Escape" });
  expect(await screen.findByText("Фильмы не найдены")).toBeInTheDocument();
  expect(search).toHaveValue("");
  expect(get.mock.calls[get.mock.calls.length - 1][1].params).toMatchObject({
    genres: "Drama", duration__lte: 90, search: undefined,
  });
});

test("semantic mode is shared in the URL and reports local fallback", async () => {
  const get = axios.get as jest.Mock;
  get.mockImplementation((url: string) => Promise.resolve({
    data: url.endsWith("/genres/") ? [] : { count: 0, results: [], next: null, fallback: true },
  }));
  render(<MemoryRouter initialEntries={["/?mode=hybrid&q=робот"]}><App /></MemoryRouter>);
  expect(await screen.findByLabelText("Искать по смыслу и названию")).toBeChecked();
  expect(await screen.findByText(/недоступен. Ищем по названию/)).toBeInTheDocument();
  expect(get.mock.calls.some(([, options]) => options?.params?.mode === "hybrid")).toBe(true);
  fireEvent.click(screen.getByTitle("Очистить фильтры"));
  expect(await screen.findByText("Фильмы не найдены")).toBeInTheDocument();
  expect(screen.getByLabelText("Поиск по названию")).toHaveValue("");
});

test("dialog returns keyboard focus to login and restores scrolling", async () => {
  render(<MemoryRouter><App /></MemoryRouter>);
  const trigger = screen.getByRole("button", { name: "Войти" });
  fireEvent.click(trigger);
  const input = await screen.findByPlaceholderText("Имя пользователя");
  expect(input).toHaveFocus();
  expect(document.body.style.overflow).toBe("hidden");
  fireEvent.keyDown(input, { key: "Escape" });
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(trigger).toHaveFocus();
  expect(document.body.style.overflow).toBe("");
});

test("unknown routes provide a path back to the catalog", async () => {
  render(<MemoryRouter initialEntries={["/missing"]}><App /></MemoryRouter>);
  expect(await screen.findByRole("heading", { name: "Страница не найдена" })).toBeVisible();
  expect(screen.getByText("Перейти в каталог")).toHaveAttribute("href", "/#catalog");
});
