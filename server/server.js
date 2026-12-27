// Serves the game and passes messages between two players who typed the same code.
// It keeps no scores and stores nothing.
'use strict';
const http = require('http'), fs = require('fs'), path = require('path'), crypto = require('crypto'), net = require('net');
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

// The page may only load its own files. The address is written out because not every browser counts wss: as 'self'.
const policy = host => {
  const ws = /^[\w.\-:[\]]{1,200}$/.test(host || '') ? ` ws://${host} wss://${host}` : '';
  return `default-src 'self'; connect-src 'self'${ws}; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`;
};

const server = http.createServer((req, res) => {
  res.setHeader('X-Content-Type-Options', 'nosniff');
  res.setHeader('Referrer-Policy', 'no-referrer');
  res.setHeader('Content-Security-Policy', policy(req.headers.host));
  if (req.method !== 'GET' && req.method !== 'HEAD') { res.writeHead(405, { Allow: 'GET, HEAD' }); return res.end(); }
  const f = files.get(req.url.split('?')[0]);
  if (!f) { res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' }); return res.end('Niet gevonden'); }
  // no-cache: the browser asks every time whether its copy is still current, so an update shows at once
  const head = { 'Content-Type': f.type, 'Cache-Control': 'no-cache', ETag: f.tag };
  if (req.headers['if-none-match'] === f.tag) { res.writeHead(304, head); return res.end(); }
  res.writeHead(200, { ...head, 'Content-Length': f.body.length });
  res.end(req.method === 'HEAD' ? undefined : f.body);
});
server.headersTimeout = 10000; server.requestTimeout = 15000; server.maxConnections = 500;

// ---- who is calling
// TRUSTED_PROXY says whose X-Forwarded-For is believed: addresses separated by commas, or "gateway" for the
// machine the container runs on. Only use it when nobody can reach this port except through that proxy.
const plain = a => (a || '').replace(/^::ffff:/i, '');
function gateway() {
  try {
    const row = fs.readFileSync('/proc/net/route', 'utf8').split('\n').map(l => l.trim().split(/\s+/)).find(l => l[1] === '00000000' && l[2] !== '00000000');
    return row[2].match(/../g).reverse().map(h => parseInt(h, 16)).join('.');
  } catch { return ''; }
}
const trusted = new Set((process.env.TRUSTED_PROXY || '').split(',').map(v => v.trim()).filter(Boolean).map(v => v === 'gateway' ? gateway() : v).filter(net.isIP));
// An IPv6 customer gets a whole /64, so that counts as one visitor
function group(ip) {
  if (net.isIP(ip) !== 6) return ip;
  const [a, b = ''] = ip.toLowerCase().split('%')[0].split('::'), left = a ? a.split(':') : [], right = b ? b.split(':') : [];
  const all = ip.includes('::') ? [...left, ...Array(Math.max(0, 8 - left.length - right.length)).fill('0'), ...right] : left;
  return all.slice(0, 4).map(h => h.replace(/^0+(?=.)/, '')).join(':') + '::';
}
let warned = false;
function visitor(req) {
  const from = plain(req.socket.remoteAddress);
  if (!trusted.has(from)) return group(from);
  // the last address is the one the proxy itself saw; anything before it can be made up by the visitor
  const seen = plain((req.headers['x-forwarded-for'] || '').split(',').pop().trim());
  if (net.isIP(seen)) return group(seen);
  if (!warned) { warned = true; console.log('Let op: de proxy geeft geen bezoekersadres door (X-Forwarded-For). De limiet per bezoeker staat uit.'); }
  return '';
}
// Refusals go to the log at most once a minute per reason, with a shortened address
const told = new Map();
function refuse(why, ip) {
  const now = Date.now(), t = told.get(why) || { at: 0, more: 0 };
  if (now - t.at < 60000) { t.more++; return; }
  const short = !ip ? 'onbekend' : ip.includes(':') ? ip.split(':').slice(0, 3).join(':') + '::' : ip.replace(/\.\d+$/, '.x');
  console.log(`${new Date(now).toISOString()} geweigerd: ${why}, van ${short}${t.more ? `, en ${t.more} keer eerder` : ''}`);
  told.set(why, { at: now, more: 0 });
}
// A bucket holds `size` and refills with `rate` per second; false when it is empty
const bucket = (size, rate) => ({ size, rate, left: size, at: Date.now() });
function take(b, n = 1) {
  const now = Date.now(); b.left = Math.min(b.size, b.left + (now - b.at) / 1000 * b.rate); b.at = now;
  if (b.left < n) return false;
  b.left -= n; return true;
}

// ---- players
const MAX = 64, PER_VISITOR = 6, MODES = ['versus', 'coop'], RELAY = new Set(['s', 'f', 'h', 'd', 'x', 'g', 'p']);
const CODE = /^[A-HJKMNP-Z2-9]{6}$/; // no I, L, O, 0 or 1: they are easily misread
// The strongest weapon does about 62 damage a second and 52 in one hit. What was still in flight can land together.
const HIT = 52, DAMAGE = [200, 75];
const wss = new WebSocketServer({ noServer: true, maxPayload: 2048 }), players = new Set(), visitors = new Map();
let order = 0;
const send = (c, m) => { if (c.ws.readyState === 1) c.ws.send(typeof m === 'string' ? m : JSON.stringify(m)); };
const clean = s => (typeof s === 'string' ? s : '').replace(/[\p{C}\p{Z}]+/gu, ' ').trim().slice(0, 14) || 'Speler';
const room = code => code ? [...players].filter(c => c.code === code && !c.peer) : [];

// Players only hear about others with the same code, at most four times a second
const changed = new Set(); let timer = null;
function lobby(code) {
  if (!code) return;
  changed.add(code);
  timer = timer || setTimeout(() => {
    timer = null;
    for (const code of changed) {
      const all = room(code), w = all.filter(c => c.wait).sort((a, b) => a.wait - b.wait)[0];
      for (const c of all) send(c, { t: 'lobby', n: all.length - 1, wait: w && w !== c ? { name: w.name, mode: w.mode } : null });
    }
    changed.clear();
  }, 250);
}
function pair(code) {
  const q = room(code).filter(c => c.wait).sort((a, b) => a.wait - b.wait);
  while (q.length > 1) {
    const [a, b] = q.splice(0, 2); // whoever waited first picks the kind of game and runs Dorn
    a.peer = b; b.peer = a; a.wait = b.wait = 0; a.side = 0; b.side = 1; a.coop = b.coop = a.mode === 'coop';
    for (const c of [a, b]) { c.damage = bucket(...DAMAGE); c.downs = bucket(2, 1 / 2.4); }
    send(a, { t: 'pair', side: 0, mode: a.mode, lv: a.lv, name: b.name });
    send(b, { t: 'pair', side: 1, mode: a.mode, lv: a.lv, name: a.name });
  }
}
function part(c, word) { const p = c.peer; if (!p) return; c.peer = p.peer = null; send(p, { t: word }); }
function close(c, why) { refuse(why, c.ip); c.ws.close(1008, why); }

// Leaves out what the game itself could never send. This slows cheating down; it does not rule it out.
function plausible(c, m) {
  if (m.t === 'h') return Number.isFinite(m.d) && m.d > 0 && m.d <= HIT && take(c.damage, Math.max(1, m.d));
  if (m.t === 'x') return c.coop && c.side === 0 && take(c.downs); // only the player who runs Dorn can say Dorn is down
  if (m.t === 'd') return take(c.downs);
  return true;
}
function enter(c, code) { // false when this visitor has tried too many codes
  code = CODE.test(code) ? code : '';
  if (code === c.code) return true;
  const old = c.code; c.code = ''; lobby(old);
  if (code && !take(c.visitor.codes)) { refuse('te veel codes', c.ip); send(c, { t: 'slow' }); return false; }
  c.code = code; return true;
}

function receive(c, raw) {
  if (!take(c.all)) return close(c, 'te veel berichten');
  let m; try { m = JSON.parse(raw); } catch { return; }
  if (!m || typeof m !== 'object' || Array.isArray(m)) return;
  if (RELAY.has(m.t)) {
    if (!c.peer) return;
    if (plausible(c, m)) send(c.peer, raw.toString()); else refuse('onmogelijke treffer', c.ip);
    return;
  }
  if (!take(c.control)) return close(c, 'te veel aanvragen');
  if (m.t === 'look') { if (c.peer) return; c.wait = 0; enter(c, m.code); }
  else if (m.t === 'wait') {
    if (c.peer || !enter(c, m.code) || !c.code) return;
    c.name = clean(m.name); c.mode = MODES.includes(m.mode) ? m.mode : 'versus'; c.lv = [0, 1, 2].includes(m.lv) ? m.lv : 1;
    c.wait = c.wait || ++order; pair(c.code);
  } else if (m.t === 'idle') c.wait = 0;
  else if (m.t === 'end') part(c, 'ended');
  else if (m.t === 'bye') { c.wait = 0; part(c, 'bye'); }
  else return;
  lobby(c.code);
}

server.on('upgrade', (req, socket, head) => {
  const no = code => { socket.write(`HTTP/1.1 ${code}\r\nConnection: close\r\n\r\n`); socket.destroy(); };
  socket.on('error', () => {});
  let host = ''; try { host = new URL(req.headers.origin).host; } catch { /* no origin: refused below */ }
  if (req.url !== '/ws') return no('404 Not Found');
  if (!host || host !== req.headers.host) { refuse('andere website', visitor(req)); return no('403 Forbidden'); } // only the game's own page may connect
  // without a known address every connection counts as its own visitor
  const ip = visitor(req), v = (ip && visitors.get(ip)) || { open: 0, tries: bucket(30, .5), codes: bucket(20, .1) };
  if (ip) visitors.set(ip, v);
  const busy = !take(v.tries) || v.open >= PER_VISITOR;
  if (busy) { refuse('te veel verbindingen', ip); return no('429 Too Many Requests'); }
  if (players.size >= MAX) { refuse('server vol', ip); return no('503 Service Unavailable'); }
  wss.handleUpgrade(req, socket, head, ws => {
    const c = { ws, ip, visitor: v, code: '', name: 'Speler', mode: 'versus', lv: 1, wait: 0, peer: null, side: 0, coop: false, alive: true, all: bucket(600, 200), control: bucket(12, 3) };
    players.add(c); v.open++;
    ws.on('message', (d, binary) => { if (!binary && ws.readyState === 1) receive(c, d); });
    ws.on('pong', () => { c.alive = true; });
    ws.on('error', () => {});
    ws.on('close', () => { players.delete(c); v.open--; c.wait = 0; const p = c.peer; part(c, 'bye'); lobby(c.code); if (p) lobby(p.code); });
  });
});
// forget visitors who left once their limits are full again
setInterval(() => { const now = Date.now(); for (const [ip, v] of visitors) if (!v.open && now - Math.max(v.tries.at, v.codes.at) > 200000) visitors.delete(ip); }, 60000).unref();
setInterval(() => { for (const c of players) { if (!c.alive) { c.ws.terminate(); continue; } c.alive = false; c.ws.ping(); } }, 5000).unref();
server.listen(PORT, () => console.log(`Tegenlicht draait op poort ${PORT}${trusted.size ? `, achter de proxy op ${[...trusted].join(', ')}` : ''}`));
for (const s of ['SIGTERM', 'SIGINT']) process.on(s, () => { for (const c of players) c.ws.terminate(); server.close(() => process.exit(0)); setTimeout(() => process.exit(0), 1000).unref(); });
