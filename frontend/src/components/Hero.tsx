import { Link } from "react-router-dom";
import { InformationCircleIcon } from "@heroicons/react/24/outline";
import { PlayIcon } from "@heroicons/react/24/solid";

export default function Hero() {
  return <section className="feature">
    <img className="art" src="/orbit.webp" alt="" />
    <div className="wrap">
      <div className="eyebrow">Фильм дня</div>
      <h1>Интерстеллар</h1>
      <div className="facts"><span>2014</span><span>Фантастика</span><span>Драма</span><span>2 ч 49 мин</span></div>
      <p>Пилот Купер отправляется сквозь червоточину в поисках нового дома для человечества. На Земле его ждёт дочь.</p>
      <div className="actions">
        <Link className="primary" to="/films/4#watch"><PlayIcon />Смотреть</Link>
        <Link className="secondary" to="/films/4"><InformationCircleIcon />Подробнее</Link>
      </div>
    </div>
  </section>;
}
