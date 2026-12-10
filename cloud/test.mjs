import w from './worker.js';
let ok = 0, bad = 0;
const check = (n, c) => { console.log((c ? 'PASS ' : 'FAIL ') + n); c ? ok++ : bad++; };
const store = new Map();
const KV = {
  async get(k, o) { const v = store.get(k); if (v == null) return null; return o?.type === 'json' ? JSON.parse(v) : v; },
  async put(k, v) { store.set(k, v); }, async delete(k) { store.delete(k); },
};
const env = { ROCAT: KV, DISCORD_CLIENT_ID: '111', DISCORD_CLIENT_SECRET: 'sec', DISCORD_BOT_TOKEN: 'bot', GUILD_ID: '999',
  ROLE_MAP: JSON.stringify({ supporter: '1580000000000000501', 'patron-5': '1580000000000000505', 'level-10': '1580000000000000610', bad: 'x' }) };
let member = { user: { id: '42', username: 'zod', global_name: 'Zodiay', avatar: 'abc' }, roles: ['1580000000000000501', '1580000000000000505', '777'], joined_at: '2026-01-01T00:00:00Z', premium_since: '2026-06-01T00:00:00Z' };
globalThis.fetch = async (u, o = {}) => {
  u = String(u);
  if (u.endsWith('/oauth2/token')) return new Response(JSON.stringify({ access_token: o.body.get('code') === 'good' ? 'AT' : '' }), { status: o.body.get('code') === 'good' ? 200 : 400 });
  if (u.endsWith('/users/@me')) return new Response(JSON.stringify(member.user));
  if (u.includes('/guilds/999/members/42')) {
    if (o.headers.Authorization !== 'Bot bot') return new Response('{}', { status: 401 });
    return member ? new Response(JSON.stringify(member)) : new Response('{}', { status: 404 });
  }
  return new Response('{}', { status: 404 });
};
const call = (path, o = {}) => w.fetch(new Request('https://rocat-cloud.test' + path, o), env);
let r = await call('/auth/start?port=80&nonce=abcdefghijklmnop');
check('rejects low port', r.status === 400);
r = await call('/auth/start?port=51234&nonce=abcdefghijklmnop');
const loc = new URL(r.headers.get('Location'));
check('redirects to discord with identify only', loc.host === 'discord.com' && loc.searchParams.get('scope') === 'identify');
const state = loc.searchParams.get('state');
r = await call(`/auth/callback?state=${state}&code=good`);
const back = new URL(r.headers.get('Location'));
check('returns to 127.0.0.1 with nonce', back.host === '127.0.0.1:51234' && back.searchParams.get('nonce') === 'abcdefghijklmnop');
const token = back.searchParams.get('token');
check('gives a token', /^[A-Za-z0-9]{40}$/.test(token));
check('stores only hashed session', [...store.keys()].every(k => !k.includes(token)));
r = await call(`/auth/callback?state=${state}&code=good`);
check('state works once', r.status === 400);
const H = { headers: { Authorization: 'Bearer ' + token } };
r = await (await call('/me', H)).json();
check('me: in server with mapped roles', r.member.inServer && r.member.roles.join() === 'supporter,patron-5');
check('me: booster + joined dates', r.member.boostingSince === '2026-06-01T00:00:00Z' && r.member.joinedAt);
check('me: profile name', r.user.name === 'Zodiay' && r.user.id === '42');
member = null;
r = await (await call('/me', H)).json();
check('me: left server', r.ok && !r.member.inServer && r.member.roles.length === 0);
check('no token -> 401', (await call('/me')).status === 401);
check('bad token -> 401', (await call('/me', { headers: { Authorization: 'Bearer ' + 'x'.repeat(40) } })).status === 401);
r = await (await call('/data', { method: 'PUT', body: JSON.stringify({ stats: { a: 1 } }), ...H })).json();
check('put data', r.ok);
check('too soon -> 429', (await call('/data', { method: 'PUT', body: '{}', ...H })).status === 429);
r = await (await call('/data', H)).json();
check('get data back', r.data.stats.a === 1);
check('rejects array', (await call('/data', { method: 'PUT', body: '[1]', ...H })).status === 400);
check('rejects huge', (await call('/data', { method: 'PUT', body: '{"x":"' + 'a'.repeat(1_600_000) + '"}', ...H })).status === 413);
r = await call(`/auth/callback?state=nope&code=good`);
check('unknown state', r.status === 400);
// cancelled sign-in
r = await call('/auth/start?port=51234&nonce=abcdefghijklmnop'); const st2 = new URL(r.headers.get('Location')).searchParams.get('state');
r = await call(`/auth/callback?state=${st2}&error=access_denied`);
check('cancel goes back with error', new URL(r.headers.get('Location')).searchParams.get('error') === 'cancelled');
r = await (await call('/data', { method: 'DELETE', ...H })).json();
check('delete all', r.ok && !store.has('d:42') && !store.has('u:42'));
check('session gone after delete', (await call('/me', H)).status === 401);
console.log(`${ok}/${ok + bad} passed`);
