import { Link } from "react-router-dom";
import Navbar from "./Navbar";
import Footer from "./Footer";

export default function Notice({ title }: { title: string }) {
  return <>
    <Navbar />
    <main className="notice wrap" role="alert">
      <div className="eyebrow">StreamKipu</div>
      <h1>{title}</h1>
      <Link to="/#catalog" className="primary">Перейти в каталог</Link>
    </main>
    <Footer />
  </>;
}
