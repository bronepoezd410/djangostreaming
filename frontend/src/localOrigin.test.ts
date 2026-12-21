import { localRedirect } from "./localOrigin";

const api = "http://localhost:8000";
test.each(["127.0.0.1", "[::1]"])("keeps the port and route on %s", host => {
  expect(localRedirect("http://" + host + ":13000/films/4?q=a#watch", api))
    .toBe("http://localhost:13000/films/4?q=a#watch");
});

test("no loop or changes to unrelated deployments", () => {
  expect(localRedirect("http://localhost:3000/", api)).toBeNull();
  expect(localRedirect("https://example.org/", api)).toBeNull();
  expect(localRedirect("http://127.0.0.1:3000/", "http://127.0.0.1:8000")).toBeNull();
});
