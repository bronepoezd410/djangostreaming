import React from "react";
import { FaStar } from "react-icons/fa";

interface Genre {
  id: number;
  name: string;
}

interface MovieDetailsProps {
  title: string;
  description: string;
  genres: Genre[];
  duration: number;
  releaseDate: string;
  averageRating?: number | null;
}

const MovieDetails: React.FC<MovieDetailsProps> = ({
  title,
  description,
  genres,
  duration,
  releaseDate,
  averageRating,
}) => {
  const genreNames = genres.length ? Array.from(new Set(genres.map(item => item.name))) : ["Неизвестный жанр"];

  // Форматируем рейтинг: 2 знака после запятой, если число, иначе "N/A"
  const formattedRating =
    averageRating !== null && !isNaN(Number(averageRating))
      ? Number(averageRating).toFixed(2)
      : "N/A";

  return <div>
    <div className="eyebrow">Фильм</div>
    <h1>{title}</h1>
    <div className="facts">
      <span>{releaseDate.slice(0, 4)}</span><span>{duration} мин</span>
      {averageRating != null && <span className="score"><FaStar /> {formattedRating}</span>}
    </div>
    <p>{description}</p>
    <div className="tags">{genreNames.map(name => <span key={name}>{name}</span>)}</div>
    <small>Премьера · {new Date(releaseDate).toLocaleDateString("ru-RU", { timeZone: "UTC" })}</small>
  </div>;
};

export default MovieDetails;
