import { API_ORIGIN } from "../config";
import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { HiTrash } from "react-icons/hi";
import { api, Review } from "../services/api";

const UserReviews = ({ userId }: { userId: number }) => {
  const [reviews, setReviews] = useState<Review[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const reviewsPerPage = 5;

  useEffect(() => {
    const controller = new AbortController();
    api.reviews(userId, controller.signal).then(result => {
      if (!controller.signal.aborted) setReviews(result);
    }).catch(() => {
      if (!controller.signal.aborted) setError("Ошибка при загрузке отзывов.");
    }).finally(() => {
      if (!controller.signal.aborted) setLoading(false);
    });
    return () => controller.abort();
  }, [userId]);

  const handleDelete = async (reviewId: number, filmId: number) => {
    if (!window.confirm("Вы уверены, что хотите удалить этот отзыв?")) return;
    try {
      await api.deleteReview(filmId, reviewId);
      setReviews(items => items.filter(item => item.id !== reviewId));
      setError("");
    } catch {
      setError("Ошибка при удалении отзыва.");
    }
  };

  const sortedReviews = useMemo(() => [...reviews].sort(
    (a, b) => Date.parse(b.rated_at) - Date.parse(a.rated_at)
  ), [reviews]);
  const totalPages = Math.ceil(reviews.length / reviewsPerPage);
  const currentPage = Math.min(page, totalPages || 1);
  const currentReviews = sortedReviews.slice((currentPage - 1) * reviewsPerPage, currentPage * reviewsPerPage);
  const handlePageChange = setPage;

  return (
    <div className="w-full p-6 bg-gray-800 rounded-xl shadow-md flex flex-col h-full">
      <h2 className="text-3xl font-bold text-center text-white mb-6 bg-gradient-to-r from-red-500 to-orange-500 bg-clip-text text-transparent">
        Ваши отзывы
      </h2>

      {error && <p className="text-red-400 text-center mb-4">{error}</p>}

      {loading ? <p role="status">Загрузка...</p> : reviews.length === 0 ? (
        <p className="text-center text-gray-400 flex-grow flex items-center justify-center">
          {!error && "Вы пока не оставили ни одного отзыва."}
        </p>
      ) : (
        <div className="space-y-4 flex-grow">
          {currentReviews.map((review) => (
            <div
              key={review.id}
              className="relative p-4 rounded-xl shadow-md transition-all duration-300 bg-gradient-to-r from-gray-800 to-gray-900 hover:shadow-lg border border-gray-700"
            >
              {/* Рейтинг в углу */}
              <div className="absolute right-2 top-2 text-yellow-400 font-semibold text-sm">
                ★ {review.rating}
              </div>
              {/* Постер и информация */}
              <div className="flex items-center mb-2">
                <img
                  src={review.film_poster || `${API_ORIGIN}/media/films/blank_film.jpg`}
                  alt={review.film_title}
                  className="w-16 h-20 object-cover rounded-xl border-2 border-red-500 mr-3 shadow-md"
                />
                <div>
                  <Link
                    to={`/films/${review.film_id}`}
                    className="text-lg font-semibold text-white hover:text-red-500 transition duration-300"
                  >
                    {review.film_title}
                  </Link>
                  <p className="text-gray-300 text-sm line-clamp-2">{review.comment}</p>
                  {review.rated_at && (
                    <p className="text-xs text-gray-400 mt-1">
                      {new Date(review.rated_at).toLocaleDateString()}
                    </p>
                  )}
                </div>
              </div>
              {/* Кнопка удаления */}
              <button
                onClick={() => handleDelete(review.id, review.film_id)}
                className="absolute bottom-2 right-2 text-white hover:text-red-500 transition-transform transform hover:scale-110"
              >
                <HiTrash size={20} />
              </button>
            </div>
          ))}
        </div>
      )}

      {/* Пагинация */}
      {totalPages > 1 && (
        <div className="flex justify-center gap-1 mt-4">
          {Array.from({ length: totalPages }, (_, i) => i + 1).map((page) => (
            <button
              key={page}
              onClick={() => handlePageChange(page)}
              className={`px-2 py-1 rounded-full text-sm font-medium ${
                currentPage === page
                  ? "bg-red-500 text-white"
                  : "bg-gray-700 text-gray-300 hover:bg-gray-600"
              } transition duration-200`}
            >
              {page}
            </button>
          ))}
        </div>
      )}
    </div>
  );
};

export default UserReviews;