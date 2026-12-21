import { memo } from "react";
import { API_ORIGIN } from "../config";
import type { FilmCard } from "../services/catalog";
import { PlayIcon } from "@heroicons/react/24/solid";

export default memo(function MovieCard({ title, image, genres, duration, average_rating, description }: Omit<FilmCard, "id">) {
  const fallback = API_ORIGIN + "/media/films/blank_film.jpg";
  return <article className="tile" title={description}>
    <div className="cover">
      <img src={image || fallback} loading="lazy" decoding="async" alt={title}
        onError={e => { if (e.currentTarget.src !== fallback) e.currentTarget.src = fallback; }} />
      {!!average_rating && <strong>★ {Number(average_rating).toFixed(1)}</strong>}
      <PlayIcon />
    </div>
    <h3>{title}</h3>
    <p>{[genres[0]?.name, duration + " мин"].filter(Boolean).join(" · ")}</p>
  </article>;
});
