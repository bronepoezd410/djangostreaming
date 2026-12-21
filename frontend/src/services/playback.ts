export function playback(viewer: number | null, film: number) {
  const prefix = "streamkipu:player:" + (viewer ?? "guest");
  const key = prefix + ":film:" + film;
  const read = (name: string) => {
    try { return localStorage.getItem(name); } catch { return null; }
  };
  const write = (name: string, value: string | null) => {
    try {
      if (value === null) localStorage.removeItem(name);
      else localStorage.setItem(name, value);
    } catch { /* Playback must work even when browser storage is disabled. */ }
  };
  const volume = Number(read(prefix + ":volume") ?? "0.8");
  return {
    volume: Number.isFinite(volume) && volume >= 0 && volume <= 1 ? volume : 0.8,
    muted: read(prefix + ":muted") === "true",
    sound(level: number, muted: boolean) {
      write(prefix + ":volume", String(level));
      write(prefix + ":muted", String(muted));
    },
    resume(duration: number) {
      const [time, length] = (read(key) || "").split("/").map(Number);
      return duration > 0 && Math.abs(length - duration) < 1 &&
        time >= 2 && time < duration - 2 ? time : 0;
    },
    save(time: number, duration: number) {
      if (!Number.isFinite(duration) || duration <= 0 || !Number.isFinite(time)) return;
      write(key, time >= 2 && time < duration - 2 ? time + "/" + duration : null);
    },
  };
}

export function formatTime(seconds: number) {
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor(seconds / 60) % 60;
  const pad = (value: number) => String(value).padStart(2, "0");
  return (hours ? hours + ":" + pad(minutes) : minutes) + ":" + pad(Math.floor(seconds % 60));
}
