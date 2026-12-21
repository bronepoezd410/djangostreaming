import { fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { api } from "../services/api";
import MoviePage from "./MoviePage";
import ProfilePage from "./ProfilePage";

jest.mock("../services/api", () => ({
  request: async () => [],
  api: {
    film: jest.fn(), comments: jest.fn(), comment: jest.fn(), deleteComment: jest.fn(),
    saveReview: jest.fn(), profile: jest.fn(), updateProfile: jest.fn(), reviews: jest.fn(),
  },
}));
jest.mock("../services/auth", () => ({ logout: jest.fn() }));

const film = {
  id: 4, title: "Test", duration: 100, image: null, description: "Test film", genres: [],
  average_rating: null, release_date: "2020-01-01", video_url: "", reviews: [],
};
const user = { id: 7, username: "viewer", first_name: "Анна", last_name: "", email: "v@example.org", avatar: null };

beforeEach(() => {
  jest.clearAllMocks();
  const payload = btoa(JSON.stringify({ user_id: 7, exp: 4102444800 }));
  localStorage.setItem("access", "test." + payload + ".test");
  localStorage.setItem("username", "viewer");
  (api.film as jest.Mock).mockResolvedValue(film);
  (api.comments as jest.Mock).mockResolvedValue([]);
  (api.profile as jest.Mock).mockResolvedValue(user);
  (api.reviews as jest.Mock).mockResolvedValue([]);
});
afterEach(() => localStorage.clear());

function openFilm() {
  render(<MemoryRouter initialEntries={["/films/4"]}>
    <Routes><Route path="/films/:id" element={<MoviePage />} /></Routes>
  </MemoryRouter>);
}

test("saves a review, updates its average and edits it without refetching", async () => {
  (api.saveReview as jest.Mock).mockImplementation(async (_id, rating, comment) => ({
    id: 55, user_id: 7, username: "viewer", rated_at: "2025-01-01", rating, comment, avatar: null,
  }));
  openFilm();
  fireEvent.click(await screen.findByText("Оставить отзыв"));
  fireEvent.click(screen.getByLabelText("Оценка 8"));
  fireEvent.change(screen.getByRole("textbox", { name: "Текст отзыва" }), { target: { value: "Хорошо" } });
  fireEvent.click(screen.getByRole("button", { name: "Отправить отзыв" }));
  expect(await screen.findByText("8.00")).toBeInTheDocument();
  fireEvent.click(screen.getByText("Ваш отзыв"));
  fireEvent.click(screen.getByText("Редактирование"));
  fireEvent.click(screen.getByLabelText("Оценка 9"));
  fireEvent.click(screen.getByText("Сохранить изменения"));
  expect(await screen.findByText("9.00")).toBeInTheDocument();
  expect(api.saveReview).toHaveBeenLastCalledWith(4, 9, "Хорошо", 55);
  expect(api.film).toHaveBeenCalledTimes(1);
});

test("comment can be added and deleted without refreshing the movie", async () => {
  (api.comment as jest.Mock).mockResolvedValue({ id: 1, user: 7, username: "viewer", text: "Hello", created_at: "2025-01-01" });
  (api.deleteComment as jest.Mock).mockResolvedValue(undefined);
  openFilm();
  const input = await screen.findByLabelText("Текст комментария");
  fireEvent.change(input, { target: { value: "Hello" } });
  fireEvent.click(screen.getByRole("button", { name: "Отправить" }));
  expect(await screen.findByText("Hello", { selector: "p" })).toBeInTheDocument();
  fireEvent.click(screen.getByText("Удалить"));
  expect(await screen.findByText("Комментариев пока нет.")).toBeInTheDocument();
  expect(api.deleteComment).toHaveBeenCalledWith(4, 1);
});

test("profile sends only the edited field", async () => {
  (api.updateProfile as jest.Mock).mockResolvedValue({ ...user, first_name: "Маша" });
  render(<MemoryRouter><ProfilePage /></MemoryRouter>);
  fireEvent.click(await screen.findByRole("button", { name: "Изменить: Имя" }));
  fireEvent.change(screen.getByLabelText("Имя"), { target: { value: "Маша" } });
  fireEvent.click(screen.getByText("Сохранить"));
  expect(await screen.findByText("Маша")).toBeInTheDocument();
  expect(api.updateProfile).toHaveBeenCalledWith({ first_name: "Маша" });
});

test("profile failure exits loading state", async () => {
  (api.profile as jest.Mock).mockRejectedValue(new Error("offline"));
  render(<MemoryRouter><ProfilePage /></MemoryRouter>);
  expect(await screen.findByText("Не удалось загрузить профиль.")).toBeInTheDocument();
});

test("invalid saved token opens the guest view instead of crashing", async () => {
  localStorage.setItem("access", "invalid");
  openFilm();
  expect(await screen.findByText("Войдите, чтобы оставить отзыв.")).toBeInTheDocument();
  expect(within(screen.getByRole("navigation")).getByText("Войти")).toBeInTheDocument();
});
