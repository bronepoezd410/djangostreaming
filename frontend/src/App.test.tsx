import React from "react";
import { fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import axios from "axios";
import App from "./App";

jest.mock("axios", () => ({ get: jest.fn() }));
jest.mock("./config", () => ({ API_ORIGIN: "http://localhost:8000", SITE_KEY: "" }));

test("guest can open login and receives a clear message without captcha configuration", async () => {
  (axios.get as jest.Mock).mockResolvedValue({ data: [] });
  render(<MemoryRouter><App /></MemoryRouter>);
  fireEvent.click(screen.getByRole("button", { name: "Войти" }));
  const password = screen.getByPlaceholderText("Пароль");
  const form = password.closest("form")!;
  fireEvent.change(screen.getByPlaceholderText("Имя пользователя"), { target: { value: "viewer" } });
  fireEvent.change(password, { target: { value: "test-password" } });
  fireEvent.click(within(form).getByRole("button", { name: "Войти" }));
  expect(await screen.findByText(/Проверка reCAPTCHA недоступна/)).toBeInTheDocument();
});
