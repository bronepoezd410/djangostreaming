import { API_ORIGIN } from "../config";
import React, { useState, useEffect, useRef, useLayoutEffect } from 'react';
import { FilmCard, Filters, loadFilms } from "../services/catalog";
import { Link } from 'react-router-dom'; // Импортируем Link
import MovieCard from './MovieCard';

// Keep only scroll coordinates and page counts, never stale film data.
const positions = new Map<string, { page: number; top: number }>();

const MovieList = ({ filters, entry }: { filters: Filters; entry: string }) => {
  const restore = useRef(positions.get(entry));
  const loaded = useRef(0);
  useLayoutEffect(() => {
    const remember = () => {
      if (!loaded.current || restore.current) return;
      positions.set(entry, { page: loaded.current, top: window.scrollY });
      if (positions.size > 40) positions.delete(positions.keys().next().value as string);
    };
    window.addEventListener("scroll", remember, { passive: true });
    return () => {
      window.removeEventListener("scroll", remember);
      remember();
    };
  }, [entry]);
  const [movies, setMovies] = useState<FilmCard[]>([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [more, setMore] = useState(false);
  const [loading, setLoading] = useState(true);
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setFailed(false);
    loadFilms(filters, page).then(({ count, next, results }) => {
      if (!active) return;
      loaded.current = page;
      setTotal(count);
      setMore(Boolean(next));
      setMovies(previous => {
        if (page === 1) return results;
        const ids = new Set(previous.map(movie => movie.id));
        return [...previous, ...results.filter(movie => !ids.has(movie.id))];
      });
      if (next && restore.current && page < restore.current.page) setPage(page + 1);
      else setLoading(false);
    }).catch(() => {
      if (active) {
        setFailed(true);
        setLoading(false);
      }
    });
    return () => { active = false; };
  }, [filters, page, attempt]);

  useLayoutEffect(() => {
    if (!loading && !failed && restore.current) {
      document.documentElement.scrollTop = restore.current.top;
      restore.current = undefined;
    }
  }, [loading, failed]);

  return (
    <div className="p-6">
      <div className="flex flex-wrap gap-x-6 gap-y-6">
        {movies.map((movie) => (
          <div key={movie.id} className="flex justify-center">
            {/* Оборачиваем MovieCard в Link */}
            <Link to={`/films/${movie.id}`}>
              <MovieCard 
                title={movie.title}
                image={movie.image || `${API_ORIGIN}/media/films/blank_film.jpg`}
                genres={movie.genres}
                description={movie.description}
                average_rating={movie.average_rating}
                duration={movie.duration}
              />
            </Link>
          </div>
        ))}
      </div>
      <div className="py-5 text-center" aria-live="polite">
        {loading ? "Загрузка…" : failed ? (
          <button onClick={() => setAttempt(n => n + 1)}>Ошибка загрузки. Повторить</button>
        ) : !total ? "Фильмы не найдены" : more ? (
          <button className="rounded-full bg-red-600 px-6 py-3 text-white"
            onClick={() => { setLoading(true); setPage(n => n + 1); }}>
            Показать ещё · {movies.length} из {total}
          </button>
        ) : null}
      </div>
    </div>
  );
};

export default MovieList;
