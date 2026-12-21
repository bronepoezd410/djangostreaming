import React from "react";
import Footer from "../components/Footer";
import Navbar from "../components/Navbar";
import UserProfile from "../components/UserProfile";
import UserReviews from "../components/UserReviews";
import { useViewerId } from "../services/session";
import { request } from "../services/api";
import { formatTime } from "../services/playback";
import { Link } from "react-router-dom";

type Entry = { id: number; film: number; title: string; position: number; duration: number };

function History({ owner }: { owner: number }) {
  const [rows, setRows] = React.useState<Entry[]>([]);
  const [error, setError] = React.useState("");
  React.useEffect(() => {
    const controller = new AbortController();
    request<Entry[]>("get", "/api/watch-history/", undefined, controller.signal, owner)
      .then(setRows).catch(() => {
        if (!controller.signal.aborted) setError("Не удалось загрузить историю.");
      });
    return () => controller.abort();
  }, [owner]);
  async function remove(id: number) {
    try {
      await request("delete", "/api/watch-history/" + id + "/", undefined, undefined, owner);
      setRows(items => items.filter(item => item.id !== id));
      setError("");
    } catch { setError("Не удалось удалить запись."); }
  }
  return <section className="mt-8 text-white">
    <h2 className="text-xl font-bold mb-4">История просмотров</h2>
    {error && <p role="alert">{error}</p>}
    {!rows.length && !error && <p>Пока нет просмотров</p>}
    {rows.map(row => <div key={row.id} className="flex items-center justify-between gap-3 py-3 border-b border-gray-700">
      <Link to={"/films/" + row.film} className="min-w-0 break-words hover:underline">
        {row.title}
        <span className="block text-sm text-gray-400">{row.duration > 0 &&
          (row.position >= row.duration - 2 ? "Просмотрено" : formatTime(row.position) + " / " + formatTime(row.duration))}</span>
      </Link>
      <button type="button" aria-label={"Убрать из истории " + row.title} onClick={() => remove(row.id)}>Убрать</button>
    </div>)}
  </section>;
}

const ProfilePage: React.FC = () => {
  const id = useViewerId();
  return (
    <div className="profile min-h-screen">
      <Navbar />
      <main className="wrap profile-content">
        <h1 className="text-4xl font-extrabold text-center text-white mb-10">
          Профиль пользователя
        </h1>
        {id === null ? <p className="text-center text-white">Войдите, чтобы открыть профиль.</p> : (
        <div key={id} className="profile-grid">
          <div className="min-w-0">
            <UserProfile />
            <History owner={id} />
          </div>
          <div className="min-w-0">
            <UserReviews userId={id} />
          </div>
        </div>
        )}
      </main>
      <Footer />
    </div>
  );
};

export default ProfilePage;
