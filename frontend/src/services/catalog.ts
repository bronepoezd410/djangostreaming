import { timeout } from "./api";
import axios from "axios";
import { API_ORIGIN } from "../config";

export interface FilmCard {
  id: number;
  title: string;
  description: string;
  image: string | null;
  genres: { id: number; name: string }[];
  average_rating: number | null;
  duration: number;
}

export interface Filters {
  smart?: boolean;
  genre: string[];
  duration: number;
  search: string;
}

interface FilmPage {
  fallback?: boolean;
  count: number;
  next: string | null;
  results: FilmCard[];
}

export const initialFilters: Filters = { genre: [], duration: 300, search: "" };
const pending = new Map<string, Promise<FilmPage>>();

// Share concurrent requests from the carousel and the grid. Never cache a completed request.
export function loadFilms(filters: Filters = initialFilters, page = 1): Promise<FilmPage> {
  const params = {
    compact: 1,
    mode: filters.smart && filters.search.trim() ? "hybrid" : undefined,
    page,
    page_size: 20,
    ordering: "-popularity",
    genres: filters.genre.join(",") || undefined,
    search: filters.search.trim() || undefined,
    duration__lte: filters.duration < 300 ? filters.duration : undefined,
  };
  const key = JSON.stringify(params);
  const existing = pending.get(key);
  if (existing) return existing;
  const request = axios.get<FilmPage>(`${API_ORIGIN}/api/films/`, { params, timeout })
    .then(({ data }) => data)
    .finally(() => pending.delete(key));
  pending.set(key, request);
  return request;
}
