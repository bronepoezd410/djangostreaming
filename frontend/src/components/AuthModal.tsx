import { SITE_KEY, LOCAL_DEMO } from "../config";
import React, { useState, useEffect } from "react";
import { login, register } from "../services/auth";


interface AuthModalProps {
  onClose: () => void;
}

const AuthModal: React.FC<AuthModalProps> = ({ onClose }) => {
  useEffect(() => {
    const overflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => { document.body.style.overflow = overflow; };
  }, []);

  const [isLogin, setIsLogin] = useState(true);
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [password2, setPassword2] = useState("");
  const [errorMessage, setErrorMessage] = useState("");
  const [recaptchaStatus, setRecaptchaStatus] = useState("");
  const [recaptchaScore, setRecaptchaScore] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [strength, setStrength] = useState<{ score: number; tips: string[] } | null>(null);
  const passwordStrength = strength && ["Слабый", "Слабый", "Средний", "Хороший", "Сильный"][strength.score];
  const passwordFeedback = strength?.tips || [];
  const passwordErrors: string[] = [];
  if (!isLogin && password) {
    if (strength && strength.score < 2) passwordErrors.push("Пароль слишком слабый. Используйте более сложный пароль.");
    if (password.length < 8) passwordErrors.push("Пароль должен содержать не менее 8 символов.");
    if (password2 && password !== password2) passwordErrors.push("Пароли не совпадают.");
  }

  useEffect(() => {
    if (LOCAL_DEMO || !SITE_KEY || document.getElementById("recaptcha-v3-script")) return;
    const script = document.createElement("script");
    script.id = "recaptcha-v3-script";
    script.src = `https://www.google.com/recaptcha/api.js?render=${encodeURIComponent(SITE_KEY)}`;
    script.async = true;
    script.onerror = () => {
      script.remove();
      setErrorMessage("Не удалось загрузить reCAPTCHA.");
    };
    document.body.appendChild(script);
  }, []);

  useEffect(() => {
    if (isLogin || !password) return;
    let active = true;
    const timer = window.setTimeout(async () => {
      try {
        const { default: evaluate } = await import("zxcvbn");
        if (!active) return;
        const result = evaluate(password);
        setStrength({ score: result.score, tips: result.feedback.suggestions });
      } catch {
        if (active) setErrorMessage("Не удалось проверить надёжность пароля.");
      }
    }, 200);
    return () => { active = false; window.clearTimeout(timer); };
  }, [isLogin, password]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (busy) return;
    if (!LOCAL_DEMO && (!SITE_KEY || !window.grecaptcha)) {
      setErrorMessage("Проверка reCAPTCHA недоступна. Проверьте настройки и подключение.");
      return;
    }
    if (!isLogin && (!strength || passwordErrors.length || password !== password2)) {
      setErrorMessage(passwordErrors[0] || "Дождитесь проверки пароля и подтвердите его.");
      return;
    }
    setBusy(true);
    setErrorMessage("");
    setRecaptchaStatus("");
    setRecaptchaScore(null);
    try {
      if (isLogin) await login(username, password);
      else await register(username, email, password, password2);
      onClose();
    } catch (error) {
      const { status, data } = error as { status?: number; data?: Record<string, unknown> };
      if (typeof data?.recaptcha_score === "number") {
        setRecaptchaScore(data.recaptcha_score);
        setRecaptchaStatus("reCAPTCHA v3 не пройдена!");
      }
      if (status === 403) setErrorMessage("Слишком много попыток входа. Попробуйте снова через час.");
      else if (status === 401) setErrorMessage("Неверный логин или пароль.");
      else {
        const messages = Object.values(data || {}).flat().filter(value => typeof value === "string");
        setErrorMessage(messages.join(" ") || "Не удалось выполнить авторизацию.");
      }
    } finally {
      setBusy(false);
    }
  };

  return (
    <>

      <div className="auth-shell fixed inset-0 flex z-50" onClick={event => {
        if (event.target === event.currentTarget) onClose();
      }} onKeyDown={event => { if (event.key === "Escape") onClose();
        if (event.key !== "Tab") return;
        const items = event.currentTarget.querySelectorAll<HTMLElement>("button:enabled,input:enabled,a[href]");
        const first = items[0], last = items[items.length - 1];
        if (event.shiftKey && event.target === first) {
          event.preventDefault();
          last.focus();
        } else if (!event.shiftKey && event.target === last) {
          event.preventDefault();
          first.focus();
        } }}>
        <div role="dialog" aria-modal="true" aria-label="Авторизация" className="auth-box">
          <button
            onClick={onClose}
            aria-label="Закрыть" className="absolute top-3 right-3 text-gray-500 hover:text-gray-900 text-2xl"
          >
            ×
          </button>
          <h2 className="text-2xl font-bold mb-6 text-center text-gray-900">
            {isLogin ? "Вход в аккаунт" : "Регистрация"}
          </h2>
          {errorMessage && (
            <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-2 mb-4 text-sm text-center">
              {errorMessage}
            </div>
          )}
          {recaptchaStatus && (
            <div
              className={
                !recaptchaStatus.includes("не пройдена")
                  ? "bg-green-100 border border-green-400 text-green-700"
                  : "bg-red-100 border border-red-400 text-red-700"
              }
              style={{ padding: "8px 16px", borderRadius: "8px", marginBottom: "16px", fontSize: "14px", textAlign: "center" }}
            >
              {recaptchaStatus}
              {recaptchaScore !== null && (
                <span> (Score: {recaptchaScore.toFixed(1)})</span>
              )}
            </div>
          )}
          <form onSubmit={handleSubmit}>
            <input
              type="text"
              autoFocus aria-label="Имя пользователя" placeholder="Имя пользователя"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="w-full p-3 border border-gray-300 mb-3 focus:outline-none text-gray-900"
              required
            />
            {!isLogin && (
              <input
                type="email"
                aria-label="Email" placeholder="Email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full p-3 border border-gray-300 mb-3 focus:outline-none text-gray-900"
                required
              />
            )}
            <input
              type="password"
              aria-label="Пароль" placeholder="Пароль"
              value={password}
              onChange={(e) => { setStrength(null); setPassword(e.target.value); }}
              className="w-full p-3 border border-gray-300 mb-3 focus:outline-none text-gray-900"
              required
            />
            {!isLogin && (
              <>
                <input
                  type="password"
                  aria-label="Подтвердите пароль" placeholder="Подтвердите пароль"
                  value={password2}
                  onChange={(e) => setPassword2(e.target.value)}
                  className="w-full p-3 border border-gray-300 mb-3 focus:outline-none text-gray-900"
                  required
                />
                {passwordErrors.length > 0 && (
                  <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-2 mb-4 text-sm">
                    <ul>
                      {passwordErrors.map((error, index) => (
                        <li key={index}>{error}</li>
                      ))}
                    </ul>
                  </div>
                )}
                {passwordStrength && (
                  <div className="mb-3 text-sm text-center">
                    <span
                      className={
                        passwordStrength === "Слабый"
                          ? "text-red-600"
                          : passwordStrength === "Средний"
                          ? "text-yellow-600"
                          : passwordStrength === "Хороший"
                          ? "text-blue-600"
                          : "text-green-600"
                      }
                    >
                      Сила пароля: {passwordStrength}
                    </span>
                    {passwordFeedback.length > 0 && (
                      <ul className="text-gray-600 mt-1">
                        {passwordFeedback.map((tip, index) => (
                          <li key={index}>• {tip}</li>
                        ))}
                      </ul>
                    )}
                  </div>
                )}
              </>
            )}
            <button
              type="submit"
              disabled={busy}
              className="w-full py-3 font-semibold text-white action-fill transition-transform transform hover:scale-105"
            >
              {isLogin ? "Войти" : "Зарегистрироваться"}
            </button>
          </form>
          <div className="text-center mt-4">
            <button
              onClick={() => { setIsLogin(!isLogin); setErrorMessage(""); setRecaptchaStatus(""); setStrength(null); }}
              disabled={busy}
              className="text-lime-300 hover:text-white font-medium transition-colors"
            >
              {isLogin ? "Нет аккаунта? Зарегистрироваться" : "Уже есть аккаунт? Войти"}
            </button>
          </div>
        </div>
      </div>
    </>
  );
};

export default AuthModal;