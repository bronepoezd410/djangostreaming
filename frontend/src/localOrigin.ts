// Compose uses localhost for both the permitted frontend origin and API cookies.
export function localRedirect(href: string, apiOrigin: string): string | null {
  const page = new URL(href);
  if (page.protocol !== "http:" || !["127.0.0.1", "[::1]"].includes(page.hostname)) return null;
  if (new URL(apiOrigin).hostname !== "localhost") return null;
  page.hostname = "localhost";
  return page.href;
}
