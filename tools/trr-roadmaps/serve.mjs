import { createServer } from "node:http";
import { readFile } from "node:fs/promises";

const port = Number(process.env.PORT);
if (!Number.isInteger(port) || port < 1 || port > 65535) {
  throw new Error("Start with make roadmaps to use the port assigned by Portless.");
}

const guide = new URL("guide.html", import.meta.url);
// Check the packaged guide before the service reports that it is listening.
await readFile(guide);

const server = createServer(async (request, response) => {
  const path = request.url.split("?")[0];
  if (path !== "/" && path !== "/guide.html") {
    response.writeHead(404).end("Roadmap page not found.");
    return;
  }
  if (request.method !== "GET" && request.method !== "HEAD") {
    response.writeHead(405, { Allow: "GET, HEAD" }).end();
    return;
  }
  try {
    const content = await readFile(guide);
    response.writeHead(200, {
      "Content-Type": "text/html; charset=utf-8",
      "Content-Length": content.length,
      "Cache-Control": "no-store",
      "X-Content-Type-Options": "nosniff",
    }).end(request.method === "HEAD" ? undefined : content);
  } catch {
    response.writeHead(503).end("The packaged roadmap is unavailable.");
  }
});

server.listen(port, "127.0.0.1", () => console.log("TRR Roadmaps is ready."));
