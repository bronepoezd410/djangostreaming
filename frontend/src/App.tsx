import Notice from "./components/Notice";
import { lazy, Suspense, useEffect } from "react";
import { Routes, Route } from "react-router-dom";
import Home from "./pages/Home";
import { verifySession } from "./services/auth";

const MoviePage = lazy(() => import("./pages/MoviePage"));
const HelpPage = lazy(() => import("./pages/HelpPage"));
const ProfilePage = lazy(() => import("./pages/ProfilePage"));

export default function App() {
  useEffect(() => {
    // Network failures should not sign the viewer out.
    verifySession().catch(() => undefined);
  }, []);

  return (
    <Suspense fallback={<p role="status" className="text-center text-gray-500">Загрузка...</p>}>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/films/:id" element={<MoviePage />} />
        <Route path="/help" element={<HelpPage />} />
        <Route path="/profile" element={<ProfilePage />} />
        <Route path="*" element={<Notice title="Страница не найдена" />} />
      </Routes>
    </Suspense>
  );
}
