import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import Recommendations from "./Recommendations";
import { request } from "../services/api";

jest.mock("../services/api", () => ({ request: jest.fn() }));

test("submits active filters and clears personal cards on account change", async () => {
  (request as jest.Mock).mockResolvedValue({ results: [{ id: 8, title: "Тест", genres: [],
    duration: 95, reasons: ["Весёлая атмосфера"] }] });
  const view = (owner: number) => <MemoryRouter><Recommendations owner={owner}
    query="друзья" genres={["Комедия"]} minutes={100} /></MemoryRouter>;
  const { rerender } = render(view(1));
  fireEvent.change(screen.getByLabelText("Настроение"), { target: { value: "Весёлое" } });
  fireEvent.click(screen.getByText("Скрыть просмотренное"));
  fireEvent.click(screen.getByText("Подобрать для меня"));
  expect(await screen.findByText("Весёлая атмосфера")).toBeInTheDocument();
  expect(request).toHaveBeenCalledWith("post", "/api/rag/recommendations/",
    { genres: ["Комедия"], minutes: 100, query: "друзья", personalized: true,
      unseen: true, mood: "Весёлое" }, expect.anything(), 1);
  rerender(view(2));
  expect(screen.queryByText("Весёлая атмосфера")).toBeNull();
});
