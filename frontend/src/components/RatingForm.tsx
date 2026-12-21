import React, { useEffect, useState } from "react";
import { api, Review } from "../services/api";
import { useViewerId } from "../services/session";

interface RatingFormProps {
  filmId: number;
  existingRating: Review | null;
  onSaved: (review: Review) => void;
}

const RatingForm = ({ filmId, existingRating, onSaved }: RatingFormProps) => {
  const isAuthenticated = useViewerId() !== null;
  const [rating, setRating] = useState(existingRating?.rating ?? 0);
  const [comment, setComment] = useState(existingRating?.comment ?? "");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState(false);
  const [isEditing, setIsEditing] = useState(false);
  const [isExpanded, setIsExpanded] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!success) return;
    const timer = window.setTimeout(() => setSuccess(false), 3000);
    return () => window.clearTimeout(timer);
  }, [success]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (saving || !isAuthenticated || (existingRating && !isEditing)) return;
    if (!rating || !comment.trim()) {
      setError("Выберите оценку и напишите отзыв.");
      return;
    }
    setSaving(true);
    setError("");
    try {
      const saved = await api.saveReview(filmId, rating, comment.trim(), existingRating?.id);
      onSaved(saved);
      setRating(saved.rating);
      setComment(saved.comment);
      setSuccess(true);
      setIsEditing(false);
      setIsExpanded(false);
    } catch {
      setError("Произошла ошибка при отправке оценки.");
    } finally {
      setSaving(false);
    }
  };

  const handleEditClick = (e: React.MouseEvent) => {
    e.preventDefault();
    setIsEditing(true);
    setIsExpanded(true);
  };

  const toggleForm = () => {
    setIsExpanded((prev) => !prev);
  };

  return (
    <div className="w-full mx-auto">
      {isAuthenticated ? (
        <div className="bg-gray-800 rounded-xl shadow-md overflow-hidden">
          {/* Заголовок с кнопкой разворачивания */}
          <div
            className="flex justify-between items-center p-4 cursor-pointer bg-gradient-to-r from-red-500 to-orange-500 rounded-t-xl"
            role="button" tabIndex={0} aria-expanded={isExpanded}
            onKeyDown={event => {
              if (event.key === "Enter" || event.key === " ") { event.preventDefault(); toggleForm(); }
            }}
            onClick={toggleForm}
          >
            <div className="flex items-center space-x-2">
              <h2 className="text-xl font-semibold text-white">
                {existingRating ? "Ваш отзыв" : "Оставить отзыв"}
              </h2>
              {existingRating && (
                <span className="text-lg text-yellow-400">
                  ★ {existingRating.rating}
                </span>
              )}
            </div>
            <span
              className={`text-white transition-transform duration-300 ${
                isExpanded ? "rotate-180" : ""
              }`}
            >
              ▼
            </span>
          </div>

          {/* Форма с анимацией */}
          <div
            className={`transition-all duration-300 ease-in-out overflow-hidden ${
              isExpanded ? "max-h-[600px] opacity-100" : "max-h-0 opacity-0"
            }`}
          >
            <form onSubmit={handleSubmit} className="p-6 space-y-6 bg-gray-800">
              {error && <p className="text-red-400 text-sm">{error}</p>}
              {success && <p className="text-green-400 text-sm">Отзыв успешно добавлен!</p>}

              <div>
                <label className="block text-lg text-white mb-2">Оценка:</label>
                <div className="flex items-center space-x-2">
                  {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((value) => (
                    <button
                      key={value}
                      aria-label={`Оценка ${value}`}
                      type="button"
                      className={`text-2xl transition-transform ${
                        rating >= value
                          ? "text-yellow-400 transform scale-125"
                          : "text-gray-300"
                      } hover:text-yellow-500 hover:scale-125`}
                      onClick={() => setRating(value)}
                      disabled={saving || (existingRating !== null && !isEditing)}
                    >
                      ★
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <label className="block text-lg text-white mb-2">Комментарий:</label>
                <textarea
                  aria-label="Текст отзыва" value={comment}
                  onChange={(e) => setComment(e.target.value)}
                  className="w-full p-4 border border-gray-600 rounded-xl bg-gray-700 text-white focus:outline-none focus:ring-2 focus:ring-red-500 shadow-md"
                  rows={4}
                  placeholder="Ваш комментарий..."
                  required
                  disabled={saving || (existingRating !== null && !isEditing)}
                />
              </div>

              {existingRating && !isEditing ? (
                <button
                  type="button"
                  onClick={handleEditClick}
                  className="w-full py-3 bg-white text-red-600 rounded-xl font-semibold shadow-lg hover:bg-red-100 transition duration-300"
                >
                  Редактирование
                </button>
              ) : (
                <button
                  type="submit" disabled={saving} aria-label={existingRating ? "Сохранить изменения" : "Отправить отзыв"}
                  className="w-full py-3 bg-white text-red-600 rounded-xl font-semibold shadow-lg hover:bg-red-100 transition duration-300"
                >
                  {existingRating ? "Сохранить изменения" : "Отправить"}
                </button>
              )}
            </form>
          </div>
        </div>
      ) : (
        <p className="text-gray-500 text-center py-4">Войдите, чтобы оставить отзыв.</p>
      )}
    </div>
  );
};

export default RatingForm;