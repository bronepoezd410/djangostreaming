import { API_ORIGIN } from "../config";
import React, { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import axios from "axios";
import { refreshToken } from "../services/auth";
import AuthModal from "./AuthModal";

const Navbar = () => {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [showModal, setShowModal] = useState(false);
  const [username, setUsername] = useState("");

  useEffect(() => {
    const token = localStorage.getItem("access");
    const storedUsername = localStorage.getItem("username");

    if (token) {
      axios
        .post(`${API_ORIGIN}/api/token/verify/`, { token })
        .then(() => {
          setIsAuthenticated(true);
          setUsername(storedUsername || "");
        })
        .catch((error) => {
          if (error.response?.status === 401 && token === localStorage.getItem("access")) {
            refreshToken().then((access) => {
              if (access) window.location.reload();
            }).catch((failure) => {
              if (failure.response?.status === 401 && token === localStorage.getItem("access")) {
                handleLogout();
              }
            });
          }
        });
    }
  }, []);

  const handleLogout = async () => {
    const refresh = localStorage.getItem("refresh");
    localStorage.removeItem("access");
    localStorage.removeItem("refresh");
    localStorage.removeItem("username");

    setIsAuthenticated(false);
    setUsername("");
    try {
      await axios.post(
        `${API_ORIGIN}/api/token/logout/`,
        refresh ? { refresh } : { browser_session: true },
        { timeout: 4000, withCredentials: true }
      );
    } catch {
      // Local logout must also work if the API is offline.
    }
    window.location.href = "/";
  };

  return (
    <nav className="bg-gradient-to-r from-red-600 to-orange-500 text-white p-4 shadow-lg">
      <div className="container mx-auto flex justify-between items-center h-16">
        <div className="text-3xl font-extrabold">
          <a href="/" className="text-white">
            <img
              src={`${API_ORIGIN}/media/films/logo.png`}
              alt="Logo"
              className="max-h-20 transition-transform transform hover:scale-105"
            />
          </a>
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

      <AuthModal isOpen={showModal} onClose={() => setShowModal(false)} />
    </nav>
  );
};

export default Navbar;
