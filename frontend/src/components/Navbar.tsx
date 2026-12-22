import { lazy, Suspense, useState, useRef } from "react";
import { Link, useNavigate, useLocation } from "react-router-dom";
import { MagnifyingGlassIcon, UserIcon } from "@heroicons/react/24/outline";
import { logout } from "../services/auth";
import { useUsername, useViewerId } from "../services/session";

const AuthModal = lazy(() => import("./AuthModal"));

const Navbar = () => {
  const trigger = useRef<HTMLButtonElement>(null);
  const [showModal, setShowModal] = useState(false);
  const isAuthenticated = useViewerId() !== null;
  const username = useUsername();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout().catch(() => undefined);
    navigate("/", { replace: true });
  };

  const { pathname, hash } = useLocation();
  const home = pathname === "/";
  return (
    <nav className="mast">
      <div className="wrap mast-inner">
        <Link to="/" className="brand" onClick={() => window.scrollTo(0, 0)}>
          <img width="34" height="32" src="/mark.svg" alt="" />StreamKipu
        </Link>
        <div className="sections">
          <Link to="/" aria-current={home && !hash ? "page" : undefined} onClick={() => window.scrollTo(0, 0)}>Главная</Link>
          <Link to="/#popular" aria-current={home && hash === "#popular" ? "location" : undefined}>Популярное</Link>
          <Link to="/#catalog" aria-current={home && hash === "#catalog" ? "location" : undefined}>Каталог</Link>
          <Link to="/help" aria-current={pathname === "/help" ? "page" : undefined}>Помощь</Link>
        </div>
        <div className="account">
          <Link to="/#search" aria-label="Найти фильм"><MagnifyingGlassIcon /></Link>
          {isAuthenticated ? <>
            <Link to="/profile" className="username">{username || "Профиль"}</Link>
            <button onClick={handleLogout}>Выйти</button>
          </> : <button ref={trigger} className="login" onClick={() => setShowModal(true)}><UserIcon />Войти</button>}
        </div>
      </div>
      {showModal && (
        <Suspense fallback={null}>
          <AuthModal onClose={() => { setShowModal(false); trigger.current?.focus(); }} />
        </Suspense>
      )}
    </nav>
  );
};

export default Navbar;
