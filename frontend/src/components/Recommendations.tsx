import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { request } from "../services/api";
import type { FilmCard } from "../services/catalog";
import MovieCard from "./MovieCard";

interface Picks {
  fallback: boolean;
  results: (FilmCard & { reasons: string[] })[];
}

interface Props {
  owner: number;
  query: string;
  genres: string[];
  minutes: number;
}

const moods = ["Уютное", "Весёлое", "Напряжённое", "Романтическое", "Мрачное", "Загадочное"];

export default function Recommendations({ owner, query, genres, minutes }: Props) {
  const [mood, setMood] = useState("");
  const [personalized, personalize] = useState(true);
  const [unseen, hideSeen] = useState(false);
  const [picks, setPicks] = useState<Picks>();
  const [status, setStatus] = useState("");
  const active = useRef<AbortController | null>(null);
  const body = JSON.stringify({ query, genres, minutes, mood, personalized, unseen });

  useEffect(() => {
    setPicks(undefined);
    setStatus("");
    return () => active.current?.abort();
  }, [body, owner]);

  async function pick() {
    active.current?.abort();
    const controller = new AbortController();
    active.current = controller;
    setPicks(undefined);
    setStatus("Подбираем фильмы…");
    try {
      const data = await request<Picks>("post", "/api/rag/recommendations/",
        JSON.parse(body), controller.signal, owner);
      if (controller.signal.aborted) return;
      setPicks(data);
      setStatus(!data.results.length ? "Нет совпадений. Попробуйте снять часть фильтров."
        : data.fallback ? "Поиск по смыслу временно недоступен. Используем слова и фильтры." : "");
    } catch {
      if (!controller.signal.aborted) setStatus("Не удалось подобрать фильмы. Повторите позже.");
    }
  }

  return <section style={{ gridColumn: "1 / -1", minWidth: 0 }}>
    <div className="flex flex-wrap items-center gap-4 my-3 text-sm">
      <select aria-label="Настроение" className="bg-neutral-900 p-3" value={mood}
        onChange={e => setMood(e.target.value)}>
        <option value="">Любое настроение</option>
        {moods.map(value => <option key={value}>{value}</option>)}
      </select>
      <label><input type="checkbox" checked={personalized}
        onChange={e => personalize(e.target.checked)} /> Учитывать оценки и просмотры</label>
      <label><input type="checkbox" checked={unseen}
        onChange={e => hideSeen(e.target.checked)} /> Скрыть просмотренное</label>
      <button className="secondary" onClick={pick}>Подобрать для меня</button>
    </div>
    <p className="text-sm text-gray-400">Подбор учитывает смысл запроса, жанры и длительность выше.
      {personalized && " Уже оценённые фильмы пропускаем."}</p>
    <p role="status">{status}</p>
    {!!picks?.results.length && <>
      <h3 className="my-4">Ваши рекомендации</h3>
      <div className="tiles">{picks.results.map(movie =>
        <Link key={movie.id} to={`/films/${movie.id}`}>
          <MovieCard {...movie} />
          <p className="text-sm text-gray-400 mt-2">{movie.reasons.join(" · ")}</p>
        </Link>)}</div>
      <h3 className="mt-8">Общий каталог</h3>
    </>}
  </section>;
}
