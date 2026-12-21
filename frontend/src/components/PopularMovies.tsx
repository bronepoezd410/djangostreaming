import { API_ORIGIN } from "../config";
import { Link } from 'react-router-dom';
import { useEffect, useState, useRef } from 'react';
import { FilmCard, loadFilms } from "../services/catalog";
import MovieCard from './MovieCard';

const PopularMovies = () => {
  const [movies, setMovies] = useState<FilmCard[]>([]);
  const movieContainerRef = useRef<HTMLDivElement | null>(null);
  const intervalRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    let active = true;
    loadFilms().then(({ results }) => {
      if (active) setMovies(results.slice(0, 10));
    }).catch(() => {
      if (active) setMovies([]);
    });

    // Автоматическая прокрутка фильмов
    const startScrolling = () => {
      if (movieContainerRef.current) {
        movieContainerRef.current.scrollLeft += 1;
      }
    };

    // Интервал для прокрутки
    intervalRef.current = setInterval(startScrolling, 20); // Скорость прокрутки (меньше - быстрее)

    return () => {
      active = false;
      if (intervalRef.current) {
        clearInterval(intervalRef.current); // Очищаем интервал при размонтировании компонента
      }
    };
  }, []);

  if (!movies.length) return null;

  return (
    <section className="bg-gray-100 py-16 w-full overflow-hidden px-4">
      <div className="text-center">
        <h2 className="text-3xl font-bold mb-8">Популярные фильмы</h2>
        <div className="relative">
          {/* Контейнер для прокрутки */}
          <div 
            ref={movieContainerRef}
            className="overflow-x-auto whitespace-nowrap py-4 scroll-smooth"
            style={{ scrollbarWidth: 'auto' }} // Скрываем скроллбар
          >
            <div className="inline-flex space-x-8">
              {movies.map((movie) => (
                <div key={movie.id} className="relative transition-all duration-300 ease-in-out">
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
                      disableHoverEffect={true} 
                    />
                  </Link>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};

export default PopularMovies;