import { lazy, Suspense, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { API_ORIGIN } from "../config";
import { logout } from "../services/auth";
import { useUsername, useViewerId } from "../services/session";

const AuthModal = lazy(() => import("./AuthModal"));

const Navbar = () => {
  const [showModal, setShowModal] = useState(false);
  const isAuthenticated = useViewerId() !== null;
  const username = useUsername();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout().catch(() => undefined);
    navigate("/", { replace: true });
  };

  return (
    <nav className="bg-gradient-to-r from-red-600 to-orange-500 text-white p-4 shadow-lg">
      <div className="container mx-auto flex justify-between items-center h-16">
        <div className="text-3xl font-extrabold">
          <Link to="/" className="text-white">
            <img
              src={`${API_ORIGIN}/media/films/logo.png`}
              alt="Logo"
              className="max-h-20 transition-transform transform hover:scale-105"
            />
          </Link>
        </div>

        <div className="space-x-6 flex items-center text-lg font-medium">
          {isAuthenticated ? (
            <>
              <Link to="/profile" className="text-white transition-colors">
                <span className="text-2xl font-bold animate-pulse">
                  Привет, {username}
                </span>
              </Link>
              <button
                onClick={handleLogout}
                className="bg-white text-red-600 px-4 py-2 rounded-lg font-semibold hover:bg-gray-200 transition"
              >
                Выйти
              </button>
            </>
          ) : (
            <button
              onClick={() => setShowModal(true)}
              className="bg-white text-red-600 px-4 py-2 rounded-lg font-semibold hover:bg-gray-200 transition"
            >
              Войти
            </button>
          )}
        </div>
      </div>

      {showModal && (
        <Suspense fallback={null}>
          <AuthModal onClose={() => setShowModal(false)} />
        </Suspense>
      )}
    </nav>
  );
};

export default Navbar;
