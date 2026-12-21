import { useEffect } from "react";
import { useLocation, useNavigationType } from "react-router-dom";
import Navbar from '../components/Navbar';
import Hero from '../components/Hero';
import PopularMovies from '../components/PopularMovies';
import Footer from '../components/Footer';
import MoviesPage from '../components/MoviesPage';

const Home = () => {
  const { hash, key } = useLocation();
  const action = useNavigationType();
  useEffect(() => {
    if (!hash || (action === "POP" && key !== "default")) return;
    const target = document.getElementById(hash.slice(1));
    target?.scrollIntoView?.({ block: "start" });
    if (hash === "#search") target?.focus({ preventScroll: true });
  }, [hash, key, action]);
  return (
      <div>
        <Navbar />
        <main>
        <Hero />
        <PopularMovies />
        <MoviesPage />
        </main>
        <Footer />
      </div>
  );
};

export default Home;
