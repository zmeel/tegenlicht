// Serves the game and passes messages between two players. It keeps no scores and stores nothing.
'use strict';
const http = require('http'), fs = require('fs'), path = require('path'), crypto = require('crypto');
const { WebSocketServer } = require('ws');
const PORT = Number(process.env.PORT) || 8080, ROOT = path.join(__dirname, '..', 'app');
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.jpg': 'image/jpeg', '.png': 'image/png', '.woff2': 'font/woff2', '.txt': 'text/plain; charset=utf-8' };

// ---- files: read once at start, so a request can never reach anything outside the app folder
const files = new Map();
(function read(dir, url) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    if (e.isDirectory()) read(path.join(dir, e.name), url + e.name + '/');
    else if (e.isFile()) {
      const body = fs.readFileSync(path.join(dir, e.name));
      files.set(url + e.name, { body, type: TYPES[path.extname(e.name)] || 'application/octet-stream', tag: '"' + crypto.createHash('sha1').update(body).digest('hex').slice(0, 20) + '"' });
    }
  }
})(ROOT, '/');
files.set('/', files.get('/index.html'));

const server = http.createServer((req, res) => {
  res.setHeader('X-Content-Type-Options', 'nosniff');
  if (req.method !== 'GET' && req.method !== 'HEAD') { res.writeHead(405, { Allow: 'GET, HEAD' }); return res.end(); }
  const f = files.get(req.url.split('?')[0]);
  if (!f) { res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' }); return res.end('Niet gevonden'); }
  // no-cache: the browser asks every time whether its copy is still current, so an update shows at once
  const head = { 'Content-Type': f.type, 'Cache-Control': 'no-cache', ETag: f.tag };
  if (req.headers['if-none-match'] === f.tag) { res.writeHead(304, head); return res.end(); }
  res.writeHead(200, { ...head, 'Content-Length': f.body.length });
  res.end(req.method === 'HEAD' ? undefined : f.body);
});

// ---- players
const MAX = 32, RATE = 400, MODES = ['versus', 'coop'], RELAY = new Set(['s', 'f', 'h', 'd', 'x', 'g', 'p']);
const wss = new WebSocketServer({ noServer: true, maxPayload: 2048 }), players = new Set();
let order = 0;
const send = (c, m) => { if (c.ws.readyState === 1) c.ws.send(typeof m === 'string' ? m : JSON.stringify(m)); };
const clean = s => (typeof s === 'string' ? s : '').replace(/[\p{C}\p{Z}]+/gu, ' ').trim().slice(0, 14) || 'Speler';

function lobby() {
  const w = [...players].filter(c => c.wait).sort((a, b) => a.wait - b.wait)[0];
  for (const c of players) if (!c.peer) send(c, { t: 'lobby', n: players.size - 1, wait: w && w !== c ? { name: w.name, mode: w.mode } : null });
}
function pair() {
  const q = [...players].filter(c => c.wait && !c.peer).sort((a, b) => a.wait - b.wait);
  while (q.length > 1) {
    const [a, b] = q.splice(0, 2); // whoever waited first picks the kind of game and runs Dorn
    a.peer = b; b.peer = a; a.wait = b.wait = 0;
    send(a, { t: 'pair', side: 0, mode: a.mode, lv: a.lv, name: b.name });
    send(b, { t: 'pair', side: 1, mode: a.mode, lv: a.lv, name: a.name });
  }
}
function part(c, word) { const p = c.peer; if (!p) return; c.peer = p.peer = null; send(p, { t: word }); }

function receive(c, raw) {
  const now = Date.now();
  if (now - c.t0 > 1000) { c.t0 = now; c.n = 0; }
  if (++c.n > RATE) return c.ws.close(1008, 'te veel berichten');
  let m; try { m = JSON.parse(raw); } catch { return; }
  if (!m || typeof m !== 'object' || Array.isArray(m)) return;
  if (RELAY.has(m.t)) { if (c.peer) send(c.peer, raw.toString()); return; }
  if (m.t === 'wait') {
    if (c.peer) return;
    c.name = clean(m.name); c.mode = MODES.includes(m.mode) ? m.mode : 'versus'; c.lv = [0, 1, 2].includes(m.lv) ? m.lv : 1;
    c.wait = c.wait || ++order; pair();
  } else if (m.t === 'idle') c.wait = 0;
  else if (m.t === 'end') part(c, 'ended');
  else if (m.t === 'bye') { c.wait = 0; part(c, 'bye'); }
  else return;
  lobby();
}

server.on('upgrade', (req, socket, head) => {
  const no = code => { socket.write(`HTTP/1.1 ${code}\r\nConnection: close\r\n\r\n`); socket.destroy(); };
  socket.on('error', () => {});
  let host = ''; try { host = new URL(req.headers.origin).host; } catch { /* no origin: refused below */ }
  if (req.url !== '/ws') return no('404 Not Found');
  if (!host || host !== req.headers.host) return no('403 Forbidden'); // only the game's own page may connect
  if (players.size >= MAX) return no('503 Service Unavailable');
  wss.handleUpgrade(req, socket, head, ws => {
    const c = { ws, name: 'Speler', mode: 'versus', lv: 1, wait: 0, peer: null, alive: true, n: 0, t0: 0 };
    players.add(c);
    ws.on('message', (d, binary) => { if (!binary) receive(c, d); });
    ws.on('pong', () => { c.alive = true; });
    ws.on('error', () => {});
    ws.on('close', () => { players.delete(c); c.wait = 0; part(c, 'bye'); lobby(); });
    lobby();
  });
});
setInterval(() => { for (const c of players) { if (!c.alive) { c.ws.terminate(); continue; } c.alive = false; c.ws.ping(); } }, 5000).unref();
server.listen(PORT, () => console.log(`Tegenlicht draait op poort ${PORT}`));
for (const s of ['SIGTERM', 'SIGINT']) process.on(s, () => { for (const c of players) c.ws.terminate(); server.close(() => process.exit(0)); setTimeout(() => process.exit(0), 1000).unref(); });
