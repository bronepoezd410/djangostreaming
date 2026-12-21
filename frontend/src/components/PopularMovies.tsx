import { ChevronLeftIcon, ChevronRightIcon } from "@heroicons/react/24/outline";
import { Link } from 'react-router-dom';
import { useEffect, useState, useRef } from 'react';
import { FilmCard, loadFilms } from "../services/catalog";
import MovieCard from './MovieCard';

const PopularMovies = () => {
  const [movies, setMovies] = useState<FilmCard[]>([]);
  const [loading, setLoading] = useState(true);
  const movieContainerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    let active = true;
    loadFilms().then(({ results }) => {
      if (active) setMovies(results.slice(0, 10));
    }).catch(() => {
      if (active) setMovies([]);
    }).finally(() => {
      if (active) setLoading(false);
    });

    return () => { active = false; };
  }, []);

  function move(direction: number) {
    const track = movieContainerRef.current;
    if (!track) return;
    const end = track.scrollWidth - track.clientWidth;
    const x = track.scrollLeft;
    const left = direction > 0 && x >= end - 1 ? 0 : direction < 0 && x < 1 ? end :
      x + direction * (track.clientWidth + parseFloat(getComputedStyle(track).columnGap));
    track.scrollTo({ left });
  }

  return <section className="wrap popular" id="popular">
    <div className="section-title">
      <h2>Популярное</h2>
      <div className="arrows">
        <button aria-label="Предыдущие фильмы" onClick={() => move(-1)}><ChevronLeftIcon /></button>
        <button aria-label="Следующие фильмы" onClick={() => move(1)}><ChevronRightIcon /></button>
      </div>
    </div>
    <div ref={movieContainerRef} className="rail">
      {loading && Array.from({ length: 7 }, (_, index) =>
        <div key={index} aria-hidden="true" className="tile">
          <div className="cover" /><h3>&nbsp;</h3><p>&nbsp;</p>
        </div>)}
      {movies.map(movie => <Link key={movie.id} to={`/films/${movie.id}`}><MovieCard {...movie} /></Link>)}
    </div>
    {!loading && !movies.length && <Link to="/#catalog">К каталогу</Link>}
  </section>;
};

export default PopularMovies;
