import { useState, useEffect } from "react";
import { useParams } from "react-router-dom";
import { api, Film, FilmComment, Review } from "../services/api";
import { useViewerId } from "../services/session";
import Navbar from "../components/Navbar";
import Footer from "../components/Footer";
import MoviePoster from "../components/MoviePoster";
import MovieDetails from "../components/MovieDetails";
import MoviePlayer from "../components/MoviePlayer";
import RatingForm from "../components/RatingForm";
import MovieReviews from "../components/MovieReviews";
import MovieComments from "../components/MovieComments";

const MoviePage = () => {
  const { id } = useParams();
  if (!id || !/^[1-9][0-9]*$/.test(id)) return <p role="alert">Фильм не найден</p>;
  return <FilmPage key={id} id={Number(id)} />;
};

function FilmPage({ id }: { id: number }) {
  const viewer = useViewerId();
  const [movie, setMovie] = useState<Film | null>(null);
  const [comments, setComments] = useState<FilmComment[]>([]);
  const [failed, setFailed] = useState(false);
  const [commentError, setCommentError] = useState(false);

  useEffect(() => {
    document.documentElement.scrollTop = 0;
    const controller = new AbortController();
    const { signal } = controller;
    api.film(id, signal).then(result => {
      if (!signal.aborted) setMovie(result);
    }).catch(() => { if (!signal.aborted) setFailed(true); });
    api.comments(id, signal).then(result => {
      if (!signal.aborted) setComments(current => [
        ...current.filter(item => !result.some(saved => saved.id === item.id)), ...result,
      ]);
    }).catch(() => { if (!signal.aborted) setCommentError(true); });
    return () => controller.abort();
  }, [id]);

  function updateReview(saved: Review) {
    setMovie(current => {
      if (!current) return current;
      const reviews = [saved, ...current.reviews.filter(item => item.id !== saved.id)];
      const total = reviews.reduce((sum, item) => sum + item.rating, 0);
      return { ...current, reviews, average_rating: total / reviews.length };
    });
  }

  if (failed) return <p role="alert" className="text-center text-gray-500">Не удалось загрузить фильм.</p>;
  if (!movie) return <p role="status" className="text-center text-gray-500">Загрузка...</p>;

  return (
    <div>
      <Navbar />
      <div className="max-w-7xl mx-auto p-6">
        <div className="flex flex-col md:flex-row items-start gap-6">
          <div className="w-full md:w-3/4 flex flex-col gap-6">
            <div className="flex flex-col md:flex-row gap-6">
              <div className="w-full md:w-1/3">
                <MoviePoster image={movie.image} title={movie.title} />
              </div>
              <div className="w-full md:w-2/3">
                <MovieDetails
                  title={movie.title}
                  description={movie.description}
                  genres={movie.genres}
                  duration={movie.duration}
                  releaseDate={movie.release_date}
                  averageRating={movie.average_rating}
                />
              </div>
            </div>
            {movie.video_url ? (
              <MoviePlayer
                key={viewer ?? "guest"}
                filmId={movie.id}
                viewer={viewer}
                videoUrl={movie.video_url}
              />
            ) : (
              <div className="relative w-full max-w-5xl mx-auto mt-10 rounded-xl overflow-hidden shadow-2xl bg-gray-900 p-4 text-center text-red-500">
                Видео недоступно
              </div>
            )}
          </div>
          <div className="w-full md:w-1/4 space-y-1">
            <RatingForm key={viewer ?? "guest"} filmId={movie.id}
              existingRating={movie.reviews.find(review => review.user_id === viewer) ?? null}
              onSaved={updateReview} />
            <MovieReviews reviews={movie.reviews} />
          </div>
        </div>
        <div className="mt-8">
          {commentError && <p role="alert">Не удалось загрузить комментарии.</p>}
          <MovieComments key={viewer ?? "guest"}
            filmId={movie.id}
            comments={comments}
            setComments={setComments}
          />
        </div>
      </div>
      <Footer />
    </div>
  );
};

export default MoviePage;