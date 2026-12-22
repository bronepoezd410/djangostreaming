import Recommendations from "./Recommendations";
import { useViewerId } from "../services/session";
import { api } from "../services/api";
import React, { useState, useEffect } from "react";
import { Filters, initialFilters } from "../services/catalog";

interface FilterProps {
  filters: Filters;
  onFilterChange: (filters: Filters) => void;
}

const MovieFilter: React.FC<FilterProps> = ({ filters, onFilterChange }) => {
  const [reset, setReset] = useState(0);
  const viewer = useViewerId();
  const [genres, setGenres] = useState<{ id: number; name: string }[]>([]);
  const [selectedGenres, setSelectedGenres] = useState<string[]>(filters.genre);
  const [duration, setDuration] = useState(filters.duration);
  const [smart, setSmart] = useState(Boolean(filters.smart));
  const [search, setSearch] = useState(filters.search);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setSelectedGenres(filters.genre);
    setDuration(filters.duration);
    setSmart(Boolean(filters.smart));
    setSearch(filters.search);
  }, [filters]);

  useEffect(() => {
    const controller = new AbortController();
    api.genres(controller.signal).then(data => {
      if (!Array.isArray(data)) throw new Error("Invalid genres");
      if (!controller.signal.aborted) setGenres(data);
    }).catch(() => {
      if (!controller.signal.aborted) setError("Не удалось загрузить жанры");
    });
    return () => controller.abort();
  }, []);

  const handleGenreChange = (genre: string) => {
    setSelectedGenres((prevState) =>
      prevState.includes(genre) ? prevState.filter((item) => item !== genre) : [...prevState, genre]
    );
  };

  const menu = React.useRef<HTMLDetailsElement>(null);
  useEffect(() => {
    const close = (e: Event) => {
      if (menu.current && !menu.current.contains(e.target as Node)) menu.current.open = false;
    };
    document.addEventListener("pointerdown", close);
    return () => document.removeEventListener("pointerdown", close);
  }, []);

  const handleFilterChange = () => {
    if (menu.current) menu.current.open = false;
    onFilterChange({ genre: selectedGenres, duration, search, smart });
  };

  const handleClearFilters = () => {
    if (menu.current) menu.current.open = false;
    setReset(value => value + 1);
    setSmart(false);
    setSelectedGenres([]);
    setDuration(initialFilters.duration);
    setSearch("");
    onFilterChange(initialFilters);
  };

  return <div className="filter">
    <label className="flex items-center gap-2 text-sm" style={{ gridColumn: "1 / -1" }}>
      <input type="checkbox" checked={smart} onChange={event => setSmart(event.target.checked)} />
      Искать по смыслу и названию
    </label>
    <input id="search" type="search" aria-label={smart ? "Поиск по смыслу" : "Поиск по названию"}
      placeholder={smart ? "Например, робот ищет друга" : "Поиск по названию"}
      maxLength={200} value={search} onChange={e => setSearch(e.target.value)}
      onKeyDown={event => {
        if (event.nativeEvent.isComposing) return;
        if (event.key === "Enter") handleFilterChange();
        if (event.key === "Escape") {
          setSearch("");
          onFilterChange({ ...filters, search: "" });
        }
      }} />
    <details ref={menu} onKeyDown={e => { if (e.key === "Escape") e.currentTarget.open = false; }}>
      <summary>Жанры{selectedGenres.length ? " · " + selectedGenres.length : ""}</summary>
      <div className="choices">
        {error && <p role="alert">{error}</p>}
        {genres.map(genre => <label key={genre.id}>
          <input type="checkbox" checked={selectedGenres.includes(genre.name)}
            onChange={() => handleGenreChange(genre.name)} />{genre.name}
        </label>)}
      </div>
    </details>
    <label className="duration">
      {duration === 300 ? "Любая длительность" : "До " + duration + " мин"}
      <input type="range" min="0" max="300" aria-label="Длительность" value={duration}
        onChange={e => setDuration(Number(e.target.value))} />
    </label>
    <button className="primary" onClick={handleFilterChange}>Применить фильтры</button>
    <button className="secondary" title="Очистить фильтры" onClick={handleClearFilters}>Сбросить</button>
    {viewer !== null && <Recommendations key={viewer + '-' + reset} owner={viewer}
      query={search.trim()} genres={selectedGenres} minutes={duration} />}
  </div>;
};

export default MovieFilter;
