import React, { useState, useRef, useEffect } from 'react';
import { API_ORIGIN } from "../config";
import { playback, formatTime } from "../services/playback";
import { activeToken } from "../services/auth";
import { openProgress } from "../services/progress";
import { PlayIcon, PauseIcon, SpeakerWaveIcon, SpeakerXMarkIcon, ArrowsPointingOutIcon } from '@heroicons/react/24/solid';
import '../styles/MoviePlayer.css';

interface MoviePlayerProps {
  filmId: number;
  viewer: number | null;
  videoUrl: string;
}

const MoviePlayer: React.FC<MoviePlayerProps> = ({ videoUrl, filmId, viewer }) => {
  const preferences = React.useMemo(() => playback(viewer, filmId), [viewer, filmId]);
  const [attempt, retry] = useState(0);
  const playerRef = useRef<HTMLVideoElement>(null);
  const remote = useRef<Awaited<ReturnType<typeof openProgress>> | null>(null);
  const started = useRef(false);
  const wrapperRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [playing, setPlaying] = useState(false);
  const [volume, setVolume] = useState(preferences.volume);
  const [muted, setMuted] = useState(preferences.muted);
  const [progress, setProgress] = useState(0);
  const [duration, setDuration] = useState(0);
  const [watermarkText, setWatermarkText] = useState('Free User');

  const [readyUrl, setReadyUrl] = useState("");
  const [message, setMessage] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    setReadyUrl("");
    setPlaying(false);
    setDuration(0);
    setProgress(0);
    setMessage("");
    const start = async () => {
      if (new URL(videoUrl).origin !== new URL(API_ORIGIN).origin) {
        throw new Error("Недопустимый источник видео.");
      }
      const access = await activeToken();
      const sync = new AbortController();
      const deadline = window.setTimeout(() => sync.abort(), 2500);
      const point = viewer === null ? null : await openProgress(viewer, filmId, sync.signal).catch(() => null);
      window.clearTimeout(deadline);
      if (controller.signal.aborted) return;
      remote.current = point;
      started.current = false;
      const response = await fetch(videoUrl, {
        method: "HEAD",
        credentials: "include",
        redirect: "error",
        signal: controller.signal,
        headers: access ? { Authorization: `Bearer ${access}` } : {},
      });
      if (controller.signal.aborted) return;
      if (!response.ok) {
        setMessage(response.status === 404 ? "Видео пока недоступно." : "Не удалось открыть видео.");
        return;
      }
      const mark = response.headers.get("X-Watermark-Text");
      if (!mark?.trim()) {
        setMessage("Не удалось получить водяной знак.");
        return;
      }
      const film = new URL(videoUrl).pathname.split("/")[3];
      setWatermarkText(`${mark}f${film}`);
      setReadyUrl(videoUrl);
    };
    const timer = window.setTimeout(() => {
      controller.abort();
      setMessage("Время ожидания видео истекло.");
    }, 15000);
    start().catch(() => {
      if (!controller.signal.aborted) setMessage("Не удалось подключиться к видеосервису.");
    }).finally(() => window.clearTimeout(timer));
    return () => { window.clearTimeout(timer); controller.abort(); };
  }, [videoUrl, attempt, viewer, filmId]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (canvas) {
      const ctx = canvas.getContext('2d');
      if (ctx) {
        canvas.width = 300;
        canvas.height = 50;
        const drawWatermark = () => {
          ctx.clearRect(0, 0, canvas.width, canvas.height);
          ctx.font = '10px Arial'; // Уменьшен размер шрифта
          ctx.fillStyle = 'rgba(255, 255, 255, 0.2)'; // Увеличена прозрачность
          ctx.textAlign = 'right';
          ctx.fillText(watermarkText, 280, 40);
        };
        drawWatermark();
        const position = () => {
          canvas.style.top = `${Math.random() * 70 + 5}%`;
          canvas.style.left = `${Math.random() * Math.max(0, (canvas.parentElement?.clientWidth || 0) - 300)}px`;
        };
        position();
        const interval = window.setInterval(position, 5000);
        return () => clearInterval(interval);
      }
    }
  }, [watermarkText, readyUrl]);

  useEffect(() => {
    const video = playerRef.current;
    if (!video || !readyUrl) return;
    let last = Date.now();
    const save = () => {
      if (video.readyState >= 1 && started.current) {
        preferences.save(video.currentTime, video.duration);
        remote.current?.save(video.currentTime, video.duration);
      }
      last = Date.now();
    };
    const checkpoint = () => { if (Date.now() - last >= 5000) save(); };
    video.addEventListener("timeupdate", checkpoint);
    video.addEventListener("seeked", save);
    video.addEventListener("pause", save);
    window.addEventListener("pagehide", save);
    return () => {
      save();
      video.removeEventListener("timeupdate", checkpoint);
      video.removeEventListener("seeked", save);
      video.removeEventListener("pause", save);
      window.removeEventListener("pagehide", save);
    };
  }, [preferences, readyUrl]);

  const toggleSound = React.useCallback(() => {
    if (!volume) setVolume(0.8);
    setMuted(volume > 0 && !muted);
  }, [volume, muted]);

  const fullscreen = () => {
    const action = document.fullscreenElement
      ? document.exitFullscreen?.() : wrapperRef.current?.requestFullscreen?.();
    action?.catch(() => undefined);
  };

  const togglePlayback = () => {
    const video = playerRef.current;
    if (!video) return;
    if (video.paused) {
      video.play().catch(() => { if (playerRef.current === video) setPlaying(false); });
    } else video.pause();
  };

  useEffect(() => {
    if (!readyUrl) return;
    const onKey = (event: KeyboardEvent) => {
      const video = playerRef.current;
      if (!video || event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey ||
          event.isComposing || document.querySelector('[role="dialog"]')) return;
      if (event.target instanceof HTMLElement &&
        event.target.closest("input,textarea,select,a,[contenteditable],[role=button]")) return;
      if (event.code === "Space" && event.target instanceof Element && event.target.closest("button")) return;
      switch (event.code) {
        case "KeyK": case "Space": if (!event.repeat) togglePlayback(); break;
        case "KeyM": if (!event.repeat) toggleSound(); break;
        case "KeyF": if (!event.repeat) fullscreen(); break;
        case "KeyJ": case "KeyL": case "ArrowLeft": case "ArrowRight": {
          if (!Number.isFinite(video.duration)) return;
          const step = event.code.startsWith("Arrow") ? 5 : 10;
          const backward = event.code === "KeyJ" || event.code === "ArrowLeft";
          video.currentTime = Math.max(0, Math.min(video.duration, video.currentTime + (backward ? -step : step)));
          break;
        }
        default: return;
      }
      event.preventDefault();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [readyUrl, toggleSound]);

  useEffect(() => {
    preferences.sound(volume, muted);
    if (playerRef.current) playerRef.current.volume = volume;
  }, [volume, muted, preferences, readyUrl]);

  if (message || readyUrl !== videoUrl) {
    return <p role="status" className="p-6 text-center text-gray-300">{message || "Подготовка видео…"}
      {message && <button className="ml-4" onClick={() => retry(n => n + 1)}>Повторить</button>}
    </p>;
  }

  const handleSeek = (e: React.ChangeEvent<HTMLInputElement>) => {
    const newProgress = parseFloat(e.target.value);
    setProgress(newProgress);
    if (playerRef.current) {
      const seekToTime = (newProgress / 100) * duration;
      if (duration > 0) playerRef.current.currentTime = seekToTime;
    }
  };

  return (
    <div className="relative w-full max-w-5xl mx-auto mt-10 overflow-hidden bg-gray-900">
      <div ref={wrapperRef} className="player-wrapper relative">
        <video
          ref={playerRef}
          className="react-player aspect-video"
          style={{ width: "100%", height: "100%" }}
          aria-label="Видеоплеер"
          crossOrigin="use-credentials"
          src={readyUrl}
          playsInline
          preload="metadata"
          muted={muted}
          onClick={togglePlayback}
          onLoadedMetadata={({ currentTarget }) => {
            const start = remote.current?.resume(currentTarget.duration) ?? preferences.resume(currentTarget.duration);
            if (start) currentTarget.currentTime = start;
          }}
          onPlay={() => { started.current = true; setPlaying(true); }}
          onPause={() => setPlaying(false)}
          onEnded={({ currentTarget }) => {
            setPlaying(false);
            preferences.save(0, currentTarget.duration);
            remote.current?.save(currentTarget.duration, currentTarget.duration);
          }}
          onDurationChange={({ currentTarget }) => {
            if (Number.isFinite(currentTarget.duration)) setDuration(currentTarget.duration);
          }}
          onTimeUpdate={({ currentTarget }) => {
            if (currentTarget.duration > 0) setProgress(currentTarget.currentTime / currentTarget.duration * 100);
          }}
          onError={() => {
            setMessage("Не удалось воспроизвести видео.");
            setReadyUrl("");
          }}
        />
        <canvas
          ref={canvasRef}
          className="absolute pointer-events-none"
          style={{ top: '10%', left: '80%' }}
        />
        <div className="controls absolute bottom-0 left-0 right-0 p-4 bg-gradient-to-t from-gray-900 to-transparent text-white flex items-center justify-between opacity-80 hover:opacity-100 transition-opacity">
          <button
            aria-label={playing ? "Пауза" : "Воспроизвести"}
            onClick={togglePlayback}
            className="p-2 hover:text-lime-300 transition-colors"
          >
            {playing ? <PauseIcon className="w-8 h-8" /> : <PlayIcon className="w-8 h-8" />}
          </button>
          <div className="flex items-center w-full mx-4">
            <span className="text-sm mr-2">{formatTime((progress / 100) * duration)}</span>
            <input
              type="range"
              min="0"
              max="100"
              aria-label="Позиция видео" step="any" value={progress}
              onChange={handleSeek}
              className="w-full h-2 bg-gray-700 cursor-pointer custom-range"
              style={{ '--progress': `${progress}%` } as React.CSSProperties}
            />
            <span className="text-sm ml-2">{formatTime(duration)}</span>
          </div>
          <div className="flex items-center">
            <button
              aria-label={muted || !volume ? "Включить звук" : "Отключить звук"}
              onClick={toggleSound}
              className="p-2 hover:text-lime-300 transition-colors"
            >
              {muted || volume === 0 ? <SpeakerXMarkIcon className="w-6 h-6" /> : <SpeakerWaveIcon className="w-6 h-6" />}
            </button>
            <input
              type="range"
              min="0"
              max="1"
              step="0.05"
              aria-label="Громкость" value={muted ? 0 : volume}
              onChange={(e) => {
                const newVolume = parseFloat(e.target.value);
                setVolume(newVolume);
                setMuted(newVolume === 0);
              }}
              className="w-20 h-2 bg-gray-700 cursor-pointer custom-range"
              style={{ '--progress': `${(muted ? 0 : volume) * 100}%` } as React.CSSProperties}
            />
          </div>
          <button
            aria-label="Полноэкранный режим"
            onClick={fullscreen}
            className="p-2 hover:text-lime-300 transition-colors"
          >
            <ArrowsPointingOutIcon className="w-6 h-6" />
          </button>
        </div>
      </div>
    </div>
  );
};

export default React.memo(MoviePlayer);
