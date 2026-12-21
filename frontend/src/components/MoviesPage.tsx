import React, { useState } from 'react';
import MovieFilter from './MovieFilter';
import { initialFilters } from "../services/catalog";
import MovieList from './MovieList';

const MoviesPage: React.FC = () => {
  const [filters, setFilters] = useState(initialFilters);

  return (
    
    <div className="flex">
      {/* Панель фильтров */}
      <div className="w-1/4">
        <MovieFilter onFilterChange={setFilters} />
      </div>

      {/* Список фильмов */}
      <div className="w-3/4">
        <MovieList key={JSON.stringify(filters)} filters={filters} />
      </div>
    </div>
  );
};

export default MoviesPage;
