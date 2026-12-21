import Notice from "../components/Notice";
import { useState, useEffect } from "react";
import { Link, useParams, useLocation } from "react-router-dom";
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
  if (!id || !/^[1-9][0-9]*$/.test(id)) return <Notice title="Фильм не найден" />;
  return <FilmPage key={id} id={Number(id)} />;
};

function FilmPage({ id }: { id: number }) {
  const { hash } = useLocation();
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

  useEffect(() => {
    if (movie?.id && hash === "#watch") document.getElementById("watch")?.scrollIntoView?.();
  }, [hash, movie?.id]);

  function updateReview(saved: Review) {
    setMovie(current => {
      if (!current) return current;
      const reviews = [saved, ...current.reviews.filter(item => item.id !== saved.id)];
      const total = reviews.reduce((sum, item) => sum + item.rating, 0);
      return { ...current, reviews, average_rating: total / reviews.length };
    });
  }

  if (failed) return <Notice title="Не удалось загрузить фильм" />;
  if (!movie) return <p role="status" className="text-center text-gray-500">Загрузка...</p>;

  return (
    <div>
      <Navbar />
      <div className="wrap detail">
        <div className="film-layout">
          <div className="film-main">
            <div className="film-intro">
              <div className="film-cover">
                <MoviePoster image={movie.image} title={movie.title} />
              </div>
              <div className="film-copy">
                <MovieDetails
                  title={movie.title}
                  description={movie.synopsis || movie.description}
                  genres={movie.genres}
                  duration={movie.duration}
                  releaseDate={movie.release_date}
                  averageRating={movie.average_rating}
                />
                {movie.atmosphere?.length ? (
                  <div className="mt-4 text-sm leading-6 text-gray-300">
                    <p><strong>Атмосфера</strong> · {movie.atmosphere.join(", ")}</p>
                    <p><strong>Темы</strong> · {movie.tags?.join(", ")}</p>
                  </div>
                ) : null}
              </div>
            </div>
            <div id="watch">
            {movie.video_url ? (
              <MoviePlayer
                key={movie.id + ":" + (viewer ?? "guest")}
                filmId={movie.id}
                viewer={viewer}
                videoUrl={movie.video_url}
              />
            ) : (
              <div className="relative w-full max-w-5xl mx-auto mt-10 overflow-hidden bg-gray-900 p-4 text-center text-red-500">
                Видео недоступно
              </div>
            )}
            </div>
          </div>
          <div className="film-aside">
            <RatingForm key={viewer ?? "guest"} filmId={movie.id}
              existingRating={movie.reviews.find(review => review.user_id === viewer) ?? null}
              onSaved={updateReview} />
            <MovieReviews reviews={movie.reviews} />
          </div>
        </div>
        {movie.guides?.map(guide => (
          <section key={guide.title} className="my-10 text-white">
            <p className="eyebrow">Что посмотреть дальше</p>
            <h2 className="text-2xl font-bold mt-2">{guide.title}</h2>
            <p className="text-gray-400 mt-2 mb-4">{guide.description}</p>
            <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
              {guide.items.map(item => (
                <Link key={item.qid} to={item.url} className="block p-5 bg-gray-900 hover:bg-gray-800">
                  <span className="text-xs text-gray-400">{item.duration} мин</span>
                  <strong className="block mt-1">{item.title} →</strong>
                  <p className="mt-2 text-sm leading-6 text-gray-300">{item.reason}</p>
                </Link>
              ))}
            </div>
          </section>
        ))}
        <div className="discussion">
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
