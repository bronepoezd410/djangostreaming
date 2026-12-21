import { request } from "./api";
import { openProgress } from "./progress";

jest.mock("./api", () => ({ request: jest.fn() }));

test("resumes matching video and serializes checkpoints with owner and revision", async () => {
  const send = request as jest.Mock;
  send.mockResolvedValueOnce({ position: 15, duration: 60, revision: 3 })
    .mockResolvedValueOnce({ revision: 4 }).mockRejectedValueOnce(new Error("conflict"));
  const state = await openProgress(7, 4, new AbortController().signal);
  expect(state.resume(60)).toBe(15);
  expect(state.resume(80)).toBe(0);
  await Promise.all([state.save(17, 60), state.save(17, 60), state.save(21, 60)]);
  await state.save(30, 60);
  expect(send).toHaveBeenCalledTimes(3);
  expect(send).toHaveBeenLastCalledWith("put", "/api/watch-history/progress/4/",
    { position: 21, duration: 60, revision: 4 }, undefined, 7);
});
