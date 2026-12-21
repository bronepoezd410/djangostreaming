import { API_ORIGIN } from "../config";
import React, { useState, useEffect } from 'react';
import { FilmCard, Filters, loadFilms } from "../services/catalog";
import { Link } from 'react-router-dom'; // Импортируем Link
import MovieCard from './MovieCard';

const MovieList = ({ filters }: { filters: Filters }) => {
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
      setTotal(count);
      setMore(Boolean(next));
      setMovies(previous => page === 1 ? results : [...previous, ...results]);
    }).catch(() => {
      if (active) setFailed(true);
    }).finally(() => {
      if (active) setLoading(false);
    });
    return () => { active = false; };
  }, [filters, page, attempt]);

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
                onError={() => {}}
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
