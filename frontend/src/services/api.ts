import axios from "axios";
import { API_ORIGIN } from "../config";
import { activeToken, refreshToken } from "./auth";
import { accessToken, identity } from "./session";
import type { FilmCard } from "./catalog";

export interface Review {
  id: number;
  user_id: number;
  username: string;
  rating: number;
  avatar: string | null;
  comment: string;
  rated_at: string;
  film_id: number;
  film_title: string;
  film_poster: string | null;
}
type ApiReview = Omit<Review, "rating"> & { rating: string | number };
const review = (data: ApiReview): Review => ({ ...data, rating: Number(data.rating) });

export interface Film extends FilmCard {
  guides?: {
    title: string;
    description: string;
    items: { qid: string; url: string; duration: number; title: string; reason: string }[];
  }[];
  synopsis?: string;
  atmosphere?: string[];
  tags?: string[];
  video_url: string;
  release_date: string;
  reviews: Review[];
}

export interface FilmComment {
  id: number;
  username: string;
  text: string;
  created_at: string;
  avatar: string | null;
  user: number;
}

export interface ProfileFields {
  username: string;
  first_name: string;
  last_name: string;
  email: string;
}
export interface Profile extends ProfileFields { avatar: string | null }

export const timeout = 15000;

export async function request<T>(method: "get" | "post" | "put" | "delete", path: string, data?: unknown, signal?: AbortSignal, owner?: number) {
  const token = await activeToken();
  if (owner !== undefined && identity(token)?.id !== owner) throw new Error("Сессия изменена");
  if (!token) throw new Error("Войдите в аккаунт.");
  const send = (access: string) => axios.request<T>({
    method, url: API_ORIGIN + path, data, signal, timeout,
    headers: { Authorization: `Bearer ${access}` },
  });
  try {
    return (await send(token)).data;
  } catch (error) {
    if (!axios.isAxiosError(error) || error.response?.status !== 401 || signal?.aborted) throw error;
    const next = token === accessToken() ? await refreshToken() : accessToken();
    if (!next || identity(next)?.id !== identity(token)?.id) throw error;
    return (await send(next)).data;
  }
}

async function get<T>(path: string, signal: AbortSignal) {
  return (await axios.get<T>(API_ORIGIN + path, { signal, timeout })).data;
}

export const api = {
  genres: (signal: AbortSignal) => get<FilmCard["genres"]>("/api/genres/", signal),
  async film(id: number, signal: AbortSignal): Promise<Film> {
    const data = await get<Omit<Film, "reviews"> & { reviews: ApiReview[] }>(`/api/films/${id}/`, signal);
    return { ...data, reviews: data.reviews.map(review) };
  },
  comments: (id: number, signal: AbortSignal) => get<FilmComment[]>(`/api/films/${id}/comments/list/`, signal),
  comment: (id: number, text: string) => request<FilmComment>("post", `/api/films/${id}/comments/`, { text }),
  deleteComment: (id: number, comment: number) => request<void>("delete", `/api/films/${id}/comments/${comment}/`),
  async saveReview(id: number, rating: number, comment: string, existing?: number) {
    const url = `/films/${id}/ratings/` + (existing ? `${existing}/` : "");
    return review(await request<ApiReview>(existing ? "put" : "post", url, { rating: rating.toFixed(2), comment }));
  },
  async reviews(userId: number, signal: AbortSignal) {
    return (await request<ApiReview[]>("get", `/api/user/${userId}/reviews/`, undefined, signal)).map(review);
  },
  deleteReview: (film: number, id: number) => request<void>("delete", `/films/${film}/ratings/${id}/delete/`),
  profile: (signal: AbortSignal) => request<Profile>("get", "/api/profile/", undefined, signal),
  updateProfile: (fields: Partial<ProfileFields>) => request<Profile>("put", "/api/profile/", fields),
  avatar(file?: File) {
    const body = new FormData();
    if (file) body.append("avatar", file);
    return request<{ avatar: string }>(file ? "put" : "delete", "/api/profile/avatar/", file ? body : undefined);
  },
};
