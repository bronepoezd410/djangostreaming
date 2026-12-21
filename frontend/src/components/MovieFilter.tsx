import { api } from "../services/api";
import React, { useState, useEffect } from "react";
import { Filters, initialFilters } from "../services/catalog";

interface FilterProps {
  filters: Filters;
  onFilterChange: (filters: Filters) => void;
}

const MovieFilter: React.FC<FilterProps> = ({ filters, onFilterChange }) => {
  const [genres, setGenres] = useState<{ id: number; name: string }[]>([]);
  const [selectedGenres, setSelectedGenres] = useState<string[]>(filters.genre);
  const [duration, setDuration] = useState(filters.duration);
  const [search, setSearch] = useState(filters.search);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setSelectedGenres(filters.genre);
    setDuration(filters.duration);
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

  const handleFilterChange = () => {
    onFilterChange({ genre: selectedGenres, duration, search });
  };

  const handleClearFilters = () => {
    setSelectedGenres([]);
    setDuration(initialFilters.duration);
    setSearch("");
    onFilterChange(initialFilters);
  };

  return (
    <div className="sticky top-4 ml-4 bg-gradient-to-br from-gray-900 to-gray-800 p-6 rounded-xl shadow-2xl z-10 mt-4 max-h-[calc(100vh-80px)] border border-gray-700 w-160 flex flex-col">
      <h2 className="text-2xl font-bold mb-6 text-white tracking-tight">Фильтры</h2>

      {error && <p className="text-red-400 mb-4 font-medium">{error}</p>}

      <div className="mb-6">
        <label className="block text-sm font-medium text-gray-300 mb-2">Поиск по названию</label>
        <input
          type="text"
          className="w-full p-3 bg-gray-700 border border-gray-600 rounded-lg text-white placeholder-gray-400 focus:ring-2 focus:ring-red-500 focus:outline-none transition duration-200"
          placeholder="Введите название фильма"
          aria-label="Поиск по названию"
          value={search}
          maxLength={200}
          onKeyDown={event => {
            if (event.nativeEvent.isComposing) return;
            if (event.key === "Enter") handleFilterChange();
            if (event.key === "Escape") {
              setSearch("");
              onFilterChange({ ...filters, search: "" });
            }
          }}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      <div className="mb-6 flex-1 overflow-hidden">
        <label className="block text-sm font-medium text-gray-300 mb-2">Жанры</label>
        <div
          className="max-h-48 overflow-y-auto pr-2 scrollbar-thin scrollbar-thumb-red-500 scrollbar-track-gray-800"
          style={{
            scrollbarWidth: "thin",
            scrollbarColor: "#ef4444 #1f2937",
          }}
        >
          <div className="grid grid-cols-2 gap-3">
            {genres.length > 0 ? (
              genres.map((genre) => (
                <label
                  key={genre.id}
                  className="flex items-center space-x-2 cursor-pointer p-2 rounded-lg hover:bg-gray-700 transition duration-300"
                >
                  <input
                    type="checkbox"
                    value={genre.name}
                    checked={selectedGenres.includes(genre.name)}
                    onChange={() => handleGenreChange(genre.name)}
                    className="w-5 h-5 text-red-500 bg-gray-800 border-gray-600 rounded-md focus:ring-red-500 focus:ring-opacity-50"
                  />
                  <span className="text-gray-200 text-sm">{genre.name}</span>
                </label>
              ))
            ) : (
              <p className="text-gray-400 text-sm col-span-2">Жанры загружаются...</p>
            )}
          </div>
        </div>
      </div>

      <div className="mb-6">
        <label className="block text-sm font-medium text-gray-300 mb-2">Продолжительность</label>
        <div className="relative w-full">
          <input
            type="range"
            min="0"
            max="300"
            value={duration}
            onChange={(e) => setDuration(Number(e.target.value))}
            className="w-full h-2 bg-gray-600 rounded-full cursor-pointer appearance-none accent-red-500"
            style={{ WebkitAppearance: "none", appearance: "none" }}
          />
          <div
            className="absolute w-5 h-5 bg-red-500 rounded-full shadow-md border-2 border-gray-800 pointer-events-none transition-transform duration-200 hover:scale-110"
            style={{
              top: "50%",
              left: `${(duration / 300) * 100}%`,
              transform: "translate(-50%, -50%)",
            }}
          ></div>
          <div
            className="absolute left-0 right-0 top-6 flex justify-center"
            style={{ transform: `translateX(${(duration / 300) * 100 - 50}%)` }}
          >
            <div className="bg-red-500 text-white text-xs px-2 py-1 rounded-full shadow-md">
              {duration === 300 ? "Без ограничения" : `≤ ${duration} мин`}
            </div>
          </div>
        </div>
        <div className="flex justify-between text-xs text-gray-400 mt-2">
          <span>0 мин</span>
          <span>Без лимита</span>
        </div>
      </div>

      <div className="flex items-center gap-3">
        <button
          className="flex-1 bg-gradient-to-r from-red-600 to-orange-500 hover:from-orange-600 hover:to-red-600 text-white py-3 rounded-full font-semibold shadow-lg transition-all duration-300 transform hover:scale-105 hover:shadow-xl"
          onClick={handleFilterChange}
        >
          Применить фильтры
        </button>
        <button
          className="w-10 h-10 bg-gray-600 hover:bg-gray-700 text-white rounded-full flex items-center justify-center shadow-md transition-all duration-300 transform hover:scale-105 hover:shadow-lg"
          onClick={handleClearFilters}
          title="Очистить фильтры"
        >
          <svg
            xmlns="http://www.w3.org/2000/svg"
            className="h-5 w-5"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>
    </div>
  );
};

export default MovieFilter;
