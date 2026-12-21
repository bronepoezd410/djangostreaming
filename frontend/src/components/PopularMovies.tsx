import { API_ORIGIN } from "../config";
import { Link } from 'react-router-dom';
import { useEffect, useState, useRef } from 'react';
import { FilmCard, loadFilms } from "../services/catalog";
import MovieCard from './MovieCard';

const PopularMovies = () => {
  const [movies, setMovies] = useState<FilmCard[]>([]);
  const movieContainerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    let active = true;
    loadFilms().then(({ results }) => {
      if (active) setMovies(results.slice(0, 10));
    }).catch(() => {
      if (active) setMovies([]);
    });

    return () => { active = false; };
  }, []);

  useEffect(() => {
    const track = movieContainerRef.current;
    if (!track || !movies.length || window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) return;

    let timer: number | undefined;
    let visible = true;
    const stop = () => {
      window.clearInterval(timer);
      timer = undefined;
    };
    const sync = () => {
      stop();
      if (visible && !document.hidden && track.scrollWidth > track.clientWidth) {
        timer = window.setInterval(() => {
          if (track.scrollLeft + track.clientWidth >= track.scrollWidth - 1) stop();
          else track.scrollLeft += 1;
        }, 20);
      }
    };
    const observer = typeof IntersectionObserver === "undefined" ? null : new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      sync();
    });
    observer?.observe(track);
    document.addEventListener("visibilitychange", sync);
    window.addEventListener("resize", sync);
    sync();
    return () => {
      stop();
      observer?.disconnect();
      document.removeEventListener("visibilitychange", sync);
      window.removeEventListener("resize", sync);
    };
  }, [movies.length]);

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