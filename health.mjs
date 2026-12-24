import { createServer } from 'node:http';

export function healthServer() {
  return createServer((req, res) => {
    if (req.url.split('?')[0] !== '/health') return res.writeHead(404).end();
    if (!['GET', 'HEAD'].includes(req.method)) {
      return res.writeHead(405, { Allow: 'GET, HEAD' }).end();
    }
    res.writeHead(200, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' });
    res.end('{"status":"ok"}');
  });
}
