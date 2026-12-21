import React, { useState } from "react";
import { api, FilmComment as Comment } from "../services/api";
import { useViewerId } from "../services/session";

interface MovieCommentsProps {
  filmId: number;
  comments: Comment[];
  setComments: React.Dispatch<React.SetStateAction<Comment[]>>;
}

const MovieComments: React.FC<MovieCommentsProps> = ({ filmId, comments, setComments }) => {
  const [newComment, setNewComment] = useState("");
  const [error, setError] = useState<string | null>(null);
  const currentUserId = useViewerId();
  const isAuthenticated = currentUserId !== null;
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!newComment.trim() || busy) return;
    setBusy(true);
    setError(null);
    try {
      const saved = await api.comment(filmId, newComment.trim());
      setComments(current => [saved, ...current]);
      setNewComment("");
    } catch {
      setError("Не удалось добавить комментарий.");
    } finally {
      setBusy(false);
    }
  };

  const handleDelete = async (id: number) => {
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      await api.deleteComment(filmId, id);
      setComments(current => current.filter(item => item.id !== id));
    } catch {
      setError("Не удалось удалить комментарий.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="w-full mx-auto">
      <h2 className="text-2xl font-semibold text-white mb-4">Комментарии</h2>
      {isAuthenticated ? (
        <form onSubmit={handleSubmit} className="mb-6">
          <textarea
            value={newComment} disabled={busy}
            onChange={(e) => setNewComment(e.target.value)}
            className="w-full p-4 border border-gray-600 rounded-xl bg-gray-700 text-white"
            rows={3}
            aria-label="Текст комментария"
            placeholder="Ваш комментарий..."
            required
          />
          {error && <p className="text-red-400 text-sm mt-2">{error}</p>}
          <button
            type="submit" disabled={busy}
            className="mt-2 py-2 px-4 bg-red-500 text-white rounded-xl hover:bg-red-600"
          >
            Отправить
          </button>
        </form>
      ) : (
        <p className="text-gray-500 mb-4">Войдите, чтобы оставить комментарий.</p>
      )}
      {comments.length > 0 ? (
        comments.map((comment) => (
          <div
            key={comment.id}
            className="p-4 rounded-xl bg-gray-800 border border-gray-700 mb-4"
          >
            <div className="flex items-center space-x-3">
              {comment.avatar ? (
                <img
                  src={comment.avatar}
                  alt={`${comment.username}'s avatar`}
                  className="w-10 h-10 rounded-full object-cover"
                />
              ) : (
                <div className="w-10 h-10 rounded-full bg-gray-600 flex items-center justify-center text-white">
                  {comment.username[0].toUpperCase()}
                </div>
              )}
              <p className="text-white font-medium">{comment.username}</p>
            </div>
            <p className="text-gray-300 mt-2">{comment.text}</p>
            <div className="flex justify-between items-center mt-1">
              <p className="text-xs text-gray-400">
                {new Date(comment.created_at).toLocaleString()}
              </p>
              {currentUserId === comment.user && (
                <button
                  disabled={busy} onClick={() => handleDelete(comment.id)}
                  className="text-sm text-red-400 hover:text-red-600"
                >
                  Удалить
                </button>
              )}
            </div>
          </div>
        ))
      ) : (
        <p className="text-gray-400">Комментариев пока нет.</p>
      )}
    </div>
  );
};

export default MovieComments;