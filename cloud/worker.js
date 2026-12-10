// ROcat Cloud: Discord sign-in, role/booster/member checks and data sync for ROcat.
//
// Bindings (set in the Cloudflare dashboard):
//   KV namespace   ROCAT
//   Variables      DISCORD_CLIENT_ID, GUILD_ID, ROLE_MAP (JSON: {"supporter": "<role id>", "patron-5": "<role id>", "level-10": "<role id>", ...})
//   Secrets        DISCORD_CLIENT_SECRET, DISCORD_BOT_TOKEN
//
// What is stored, per Discord user: a hashed session token, their name/avatar, and the ROcat data blob
// the app uploads (stats, badges, settings). Never Roblox cookies or passwords: the app does not send them.

const API = 'https://discord.com/api/v10';
const SESSION_DAYS = 180;
const MAX_BLOB = 1_500_000;           // bytes
const MIN_WRITE_GAP = 15;             // seconds between uploads per user

export default {
  async fetch(req, env) {
    try {
      return await route(req, env);
    } catch (e) {
      return json({ ok: false, error: 'Server error' }, 500);
    }
  },
};

async function route(req, env) {
  const url = new URL(req.url);
  const p = url.pathname.replace(/\/+$/, '') || '/';
  if (req.method === 'GET' && p === '/') return json({ ok: true, service: 'rocat-cloud', version: 1 });
  if (req.method === 'GET' && p === '/auth/start') return authStart(url, env);
  if (req.method === 'GET' && p === '/auth/callback') return authCallback(url, env);

  const sess = await session(req, env);
  if (!sess) return json({ ok: false, error: 'Not signed in' }, 401);
  if (req.method === 'GET' && p === '/me') return me(sess, env);
  if (req.method === 'GET' && p === '/data') return getData(sess, env);
  if (req.method === 'PUT' && p === '/data') return putData(req, sess, env);
  if (req.method === 'DELETE' && p === '/data') return deleteAll(req, sess, env);
  if (req.method === 'POST' && p === '/auth/logout') {
    await env.ROCAT.delete('s:' + sess.hash);
    return json({ ok: true });
  }
  return json({ ok: false, error: 'Not found' }, 404);
}

/* ------------------------------------------------------------ sign-in */
async function authStart(url, env) {
  const port = Number(url.searchParams.get('port'));
  const nonce = url.searchParams.get('nonce') || '';
  if (!Number.isInteger(port) || port < 1024 || port > 65535 || !/^[A-Za-z0-9_-]{16,64}$/.test(nonce))
    return page('Link failed', 'That sign-in link is not valid. Start again from ROcat.', 400);
  const state = rand(24);
  await env.ROCAT.put('st:' + state, JSON.stringify({ port, nonce }), { expirationTtl: 600 });
  const q = new URLSearchParams({
    client_id: env.DISCORD_CLIENT_ID, response_type: 'code', scope: 'identify',
    redirect_uri: url.origin + '/auth/callback', state, prompt: 'consent',
  });
  return Response.redirect('https://discord.com/oauth2/authorize?' + q, 302);
}

async function authCallback(url, env) {
  const state = url.searchParams.get('state') || '';
  const code = url.searchParams.get('code') || '';
  const raw = /^[A-Za-z0-9]{1,64}$/.test(state) ? await env.ROCAT.get('st:' + state) : null;
  if (!raw) return page('Link expired', 'This sign-in took too long or was already used. Start again from ROcat.', 400);
  await env.ROCAT.delete('st:' + state);
  const { port, nonce } = JSON.parse(raw);
  const back = (q) => Response.redirect(`http://127.0.0.1:${port}/rocat-callback?${new URLSearchParams({ nonce, ...q })}`, 302);
  if (!code) return back({ error: url.searchParams.get('error') === 'access_denied' ? 'cancelled' : 'failed' });

  const tok = await fetch(API + '/oauth2/token', {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({
      client_id: env.DISCORD_CLIENT_ID, client_secret: env.DISCORD_CLIENT_SECRET,
      grant_type: 'authorization_code', code, redirect_uri: url.origin + '/auth/callback',
    }),
  });
  if (!tok.ok) return back({ error: 'failed' });
  const { access_token } = await tok.json();
  const ur = await fetch(API + '/users/@me', { headers: { Authorization: 'Bearer ' + access_token } });
  if (!ur.ok) return back({ error: 'failed' });
  const u = await ur.json();
  // the Discord token is only used here, once, and never stored
  const token = rand(40);
  await env.ROCAT.put('s:' + await sha(token), JSON.stringify({ uid: u.id, t: now() }), { expirationTtl: SESSION_DAYS * 86400 });
  await env.ROCAT.put('u:' + u.id, JSON.stringify(profile(u)));
  return back({ token });
}

async function session(req, env) {
  const m = /^Bearer ([A-Za-z0-9]{20,80})$/.exec(req.headers.get('Authorization') || '');
  if (!m) return null;
  const hash = await sha(m[1]);
  const raw = await env.ROCAT.get('s:' + hash);
  if (!raw) return null;
  return { ...JSON.parse(raw), hash };
}

/* ------------------------------------------------------------ who am I + server roles */
async function me(sess, env) {
  const user = JSON.parse((await env.ROCAT.get('u:' + sess.uid)) || '{}');
  const r = await fetch(`${API}/guilds/${env.GUILD_ID}/members/${sess.uid}`, { headers: { Authorization: 'Bot ' + env.DISCORD_BOT_TOKEN } });
  let member = { inServer: false, joinedAt: null, boostingSince: null, roles: [] };
  if (r.ok) {
    const m = await r.json();
    const map = roleMap(env);
    member = {
      inServer: true,
      joinedAt: m.joined_at || null,
      boostingSince: m.premium_since || null,
      roles: (m.roles || []).map(id => map[id]).filter(Boolean),
    };
    if (m.user) await env.ROCAT.put('u:' + sess.uid, JSON.stringify(profile(m.user, m.nick)));
    return json({ ok: true, user: { ...user, ...profile(m.user || {}, m.nick) , id: sess.uid }, member });
  }
  if (r.status !== 404) return json({ ok: false, error: 'Discord is not answering right now' }, 502);
  return json({ ok: true, user: { ...user, id: sess.uid }, member });
}

function roleMap(env) {
  try {
    const m = JSON.parse(env.ROLE_MAP || '{}');
    const out = {};
    for (const [key, id] of Object.entries(m)) if (/^[a-z]+(-\d+)?$/.test(key) && /^\d{5,25}$/.test(String(id))) out[String(id)] = key;
    return out;
  } catch { return {}; }
}

/* ------------------------------------------------------------ data sync */
async function getData(sess, env) {
  const raw = await env.ROCAT.get('d:' + sess.uid);
  return json({ ok: true, ...(raw ? JSON.parse(raw) : { updated: 0, data: null }) });
}

async function putData(req, sess, env) {
  const body = await req.text();
  if (body.length > MAX_BLOB) return json({ ok: false, error: 'Too much data' }, 413);
  let data;
  try { data = JSON.parse(body); } catch { return json({ ok: false, error: 'Bad data' }, 400); }
  if (!data || typeof data !== 'object' || Array.isArray(data)) return json({ ok: false, error: 'Bad data' }, 400);
  const prev = await env.ROCAT.get('d:' + sess.uid, { type: 'json' });
  if (prev && now() - prev.updated < MIN_WRITE_GAP) return json({ ok: false, error: 'Slow down' }, 429);
  const rec = { updated: now(), data };
  await env.ROCAT.put('d:' + sess.uid, JSON.stringify(rec));
  return json({ ok: true, updated: rec.updated });
}

async function deleteAll(req, sess, env) {
  await env.ROCAT.delete('d:' + sess.uid);
  await env.ROCAT.delete('u:' + sess.uid);
  await env.ROCAT.delete('s:' + sess.hash);
  return json({ ok: true });
}

/* ------------------------------------------------------------ helpers */
function profile(u, nick) {
  return {
    id: u.id, name: nick || u.global_name || u.username || '',
    username: u.username || '', avatar: u.avatar ? `https://cdn.discordapp.com/avatars/${u.id}/${u.avatar}.png?size=128` : '',
  };
}
const now = () => Math.floor(Date.now() / 1000);
function rand(n) {
  const a = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789';
  const b = crypto.getRandomValues(new Uint8Array(n));
  return Array.from(b, x => a[x % 62]).join('');
}
async function sha(s) {
  const d = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s));
  return Array.from(new Uint8Array(d), x => x.toString(16).padStart(2, '0')).join('');
}
function json(o, status = 200) {
  return new Response(JSON.stringify(o), { status, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } });
}
function page(title, text, status = 200) {
  const h = `<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>${title}</title>
<body style="margin:0;display:grid;place-items:center;height:100vh;background:#0b1020;color:#e8ecf8;font:15px system-ui,sans-serif">
<div style="text-align:center;max-width:420px;padding:24px"><div style="font-size:42px">ᓚᘏᗢ</div><h2>${title}</h2><p style="color:#9aa4bf">${text}</p></div>`;
  return new Response(h, { status, headers: { 'Content-Type': 'text/html; charset=utf-8' } });
}
