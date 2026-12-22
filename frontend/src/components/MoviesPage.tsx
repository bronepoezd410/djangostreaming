import React, { useMemo } from 'react';
import MovieFilter from './MovieFilter';
import { useLocation, useSearchParams } from "react-router-dom";
import { Filters, initialFilters } from "../services/catalog";
import MovieList from './MovieList';

const MoviesPage: React.FC = () => {
  const [query, navigate] = useSearchParams();
  const location = useLocation();
  const filters = useMemo(() => {
    const limit = query.get("minutes");
    return {
      smart: query.get("mode") === "hybrid",
      search: (query.get("q") || "").trim().slice(0, 200),
      genre: Array.from(new Set(query.getAll("genre").filter(Boolean))).slice(0, 50),
      duration: limit && /^\d{1,3}$/.test(limit) && Number(limit) < 300
        ? Number(limit) : initialFilters.duration,
    };
  }, [query]);

  function setFilters(next: Filters) {
    const params = new URLSearchParams(query);
    for (const key of ["q", "genre", "minutes", "mode"]) params.delete(key);
    if (next.smart) params.set("mode", "hybrid");
    if (next.search.trim()) params.set("q", next.search.trim());
    next.genre.forEach(value => params.append("genre", value));
    if (next.duration < 300) params.set("minutes", String(next.duration));
    if (params.toString() !== query.toString()) navigate(params);
  }

  return <section id="catalog" className="wrap catalog">
    <h2>Каталог фильмов</h2>
    <MovieFilter filters={filters} onFilterChange={setFilters} />
    <MovieList key={location.key} entry={location.key} filters={filters} />
  </section>;
};

export default MoviesPage;
