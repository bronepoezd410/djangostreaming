import { formatTime, playback } from "./playback";

beforeEach(() => localStorage.clear());

test("resume separates films, viewers and anonymous playback", () => {
  playback(2, 7).save(72, 120);
  expect(playback(2, 7).resume(120)).toBe(72);
  expect(playback(3, 7).resume(120)).toBe(0);
  expect(playback(null, 7).resume(120)).toBe(0);
  expect(playback(2, 8).resume(120)).toBe(0);
  expect(playback(2, 7).resume(130)).toBe(0);
});

test("finished and restarted movies do not reopen at the end", () => {
  const film = playback(null, 1);
  film.save(33, 100);
  film.save(99, 100);
  expect(film.resume(100)).toBe(0);
  film.save(20, 100);
  film.save(0, 100);
  expect(film.resume(100)).toBe(0);
});

test("sound preferences follow the viewer across films", () => {
  playback(1, 5).sound(0.35, true);
  expect(playback(1, 8)).toMatchObject({ volume: 0.35, muted: true });
  expect(playback(null, 5)).toMatchObject({ volume: 0.8, muted: false });
});

test("unavailable storage is optional", () => {
  const blocked = jest.spyOn(Storage.prototype, "setItem").mockImplementation(() => { throw new Error(); });
  try {
    playback(1, 1).save(10, 90);
    expect(playback(1, 1).resume(90)).toBe(0);
  } finally { blocked.mockRestore(); }
});

test("feature-length times include hours", () => {
  expect(formatTime(3599)).toBe("59:59");
  expect(formatTime(3661)).toBe("1:01:01");
});
