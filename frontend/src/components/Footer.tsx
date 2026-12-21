import { Link } from "react-router-dom";
import { ArrowUpIcon } from "@heroicons/react/24/outline";

export default function Footer() {
  return <footer className="wrap foot">
    <Link to="/">© {new Date().getFullYear()} StreamKipu</Link>
    <button onClick={() => window.scrollTo(0, 0)}>Наверх <ArrowUpIcon /></button>
  </footer>;
}
