import { request } from "./api";

type Point = { position: number; duration: number; revision: number };

export async function openProgress(owner: number, film: number, signal: AbortSignal) {
  const url = "/api/watch-history/progress/" + film + "/";
  const point = await request<Point>("get", url, undefined, signal, owner);
  let revision = point.revision;
  let previous = -1;
  let pending = Promise.resolve();
  let stopped = false;
  return {
    resume(duration: number) {
      return Math.abs(duration - point.duration) < 1 && point.position >= 2 &&
        point.position < duration - 2 ? point.position : 0;
    },
    save(time: number, length: number) {
      const duration = Math.round(length);
      const position = Math.min(duration, Math.floor(time));
      if (!Number.isFinite(position) || !Number.isFinite(duration) || duration < 1 ||
          position < 0 || position === previous) return pending;
      previous = position;
      pending = pending.then(async () => {
        if (stopped) return;
        const next = await request<Point>("put", url, { position, duration, revision }, undefined, owner);
        revision = next.revision;
      }).catch(() => { stopped = true; });
      return pending;
    },
  };
}
