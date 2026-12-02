import { createServer } from "node:http";
import { readFile } from "node:fs/promises";

const port = Number(process.env.PORT);
if (!Number.isInteger(port) || port < 1 || port > 65535) {
  throw new Error("Start with make roadmaps to use the port assigned by Portless.");
}

const pages = new Map([
  ["/guide.html", [new URL("guide.html", import.meta.url), "text/html"]],
  ["/surveys.md", [new URL("surveys.md", import.meta.url), "text/markdown"]],
  ["/screen-time-analysis.md", [new URL("screen-time-analysis.md", import.meta.url), "text/markdown"]],
]);
await Promise.all([...pages.values()].map(([file]) => readFile(file)));

const server = createServer(async (request, response) => {
  const path = request.url.split("?")[0];
  const page = pages.get(path === "/" ? "/guide.html" : path);
  if (!page) {
    response.writeHead(404).end("Roadmap page not found.");
    return;
  }
  if (request.method !== "GET" && request.method !== "HEAD") {
    response.writeHead(405, { Allow: "GET, HEAD" }).end();
    return;
  }
  try {
    const [file, type] = page;
    const content = await readFile(file);
    response.writeHead(200, {
      "Content-Type": type + "; charset=utf-8",
      "Content-Length": content.length,
      "Cache-Control": "no-store",
      "X-Content-Type-Options": "nosniff",
    }).end(request.method === "HEAD" ? undefined : content);
  } catch {
    response.writeHead(503).end("The packaged roadmap is unavailable.");
  }
});

server.listen(port, "127.0.0.1", () => console.log("TRR Roadmaps is ready."));
