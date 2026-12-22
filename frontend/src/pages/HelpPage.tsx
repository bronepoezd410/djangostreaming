import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import Navbar from "../components/Navbar";
import Footer from "../components/Footer";
import { request } from "../services/api";
import { useViewerId } from "../services/session";

interface HelpResult {
  answer: { title: string; text: string; url: string } | null;
  related: string[];
  fallback: boolean;
}

const examples = ["Как продолжить просмотр на другом устройстве?",
  "Как убрать фильм из истории?", "Как работают персональные рекомендации?",
  "Как поменять или удалить фотографию профиля?", "Почему у разных фильмов один и тот же короткий ролик?"];
const links = new Map([["/profile", "Открыть профиль"], ["/#catalog", "Перейти в каталог"], ["/", "На главную"]]);

function Questions({ owner }: { owner: number }) {
  const [query, setQuery] = useState("");
  const [result, setResult] = useState<HelpResult>();
  const [status, setStatus] = useState("");
  const active = useRef<AbortController | null>(null);
  useEffect(() => () => active.current?.abort(), []);

  async function ask(question: string) {
    if (!question.trim()) return;
    active.current?.abort();
    const controller = new AbortController();
    active.current = controller;
    setQuery(question);
    setResult(undefined);
    setStatus("Ищу в справке…");
    try {
      const data = await request<HelpResult>("post", "/api/rag/assistant/",
        { query: question.trim() }, controller.signal, owner);
      if (controller.signal.aborted) return;
      setResult(data);
      setStatus(data.answer ? "" : "В справке нет точного ответа. Попробуйте уточнить вопрос или выбрать тему ниже.");
    } catch {
      if (!controller.signal.aborted) setStatus("Не удалось получить ответ. Повторите попытку позже.");
    }
  }

  const answer = result?.answer;
  return <>
    <form className="flex flex-wrap gap-2 my-6" onSubmit={e => { e.preventDefault(); ask(query); }}>
      <input className="bg-neutral-900 p-4 flex-1 min-w-0 w-full basis-72" aria-label="Вопрос о сайте"
        autoComplete="off" maxLength={255} placeholder="Как найти фильм по сюжету?" value={query}
        onChange={e => {
          active.current?.abort();
          setQuery(e.target.value);
          setStatus("");
          setResult(undefined);
        }} />
      <button className="primary" disabled={!query.trim()}>Спросить</button>
    </form>
    <p className="text-sm text-gray-400">Не указывайте пароли и личные данные. Помощник только объясняет действия.</p>
    <div aria-live="polite" className="my-6">
      {status && <p>{status}</p>}
      {result?.fallback && <p>Поиск по смыслу недоступен. Использую ключевые слова.</p>}
      {answer && <article className="bg-neutral-900 p-5">
        <h2 className="text-xl">{answer.title}</h2>
        <p className="my-4">{answer.text}</p>
        {links.has(answer.url) && <Link className="underline" to={answer.url}>{links.get(answer.url)}</Link>}
      </article>}
    </div>
    <h2 className="text-xl">{result?.related.length ? "Похожие вопросы" : "Частые вопросы"}</h2>
    <div className="grid mt-3">{(result?.related.length ? result.related : examples).map(q =>
      <button className="text-left py-3 border-b border-neutral-800" key={q} onClick={() => ask(q)}>{q}</button>)}</div>
  </>;
}

export default function HelpPage() {
  const owner = useViewerId();
  useEffect(() => { window.scrollTo(0, 0); }, []);
  return <>
    <Navbar />
    <main className="wrap py-10" style={{ maxWidth: 780, minHeight: "70vh" }}>
      <p className="eyebrow">STREAMKIPU</p>
      <h1 className="text-3xl font-bold my-4">Помощь по сайту</h1>
      {owner === null ? <>
        <p>Чтобы задать вопрос помощнику, нажмите «Войти» вверху страницы. Для регистрации выберите «Нет аккаунта? Зарегистрироваться».</p>
        <p className="my-5">Искать фильмы можно без входа. Введите название или отметьте «Искать по смыслу и названию» и опишите сюжет.</p>
        <Link className="underline" to="/#search">Найти фильм в каталоге</Link>
      </> : <Questions key={owner} owner={owner} />}
    </main>
    <Footer />
  </>;
}
