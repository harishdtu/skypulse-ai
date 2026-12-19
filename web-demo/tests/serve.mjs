import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { resolve, extname, sep } from "node:path";
const root = resolve("out");
const types = {
  ".js": "text/javascript",
  ".html": "text/html",
  ".css": "text/css",
  ".txt": "text/plain",
};
createServer(async (req, res) => {
  const url = new URL(req.url, "http://localhost");
  const path = resolve(
    root,
    "." +
      url.pathname.replace(/^\/skypulse-ai\//, "/") +
      (url.pathname.endsWith("/") ? "index.html" : ""),
  );
  if (!path.startsWith(root + sep)) {
    res.writeHead(403).end();
    return;
  }
  try {
    const data = await readFile(path);
    res.writeHead(200, {
      "Content-Type": types[extname(path)] || "application/octet-stream",
    });
    res.end(data);
  } catch {
    res.writeHead(404).end();
  }
}).listen(4173, "127.0.0.1");
