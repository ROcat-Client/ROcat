/* ROcat badges: tiered badge art, satisfying unlock popups, the Badges page and a 3-badge showcase on Home */
'use strict';

/* ---------------------------------------------------------------- materials (low tier -> high tier) */
const BMAT = [
  { n: 'Copper', h: '#ffe0cc', a: '#dc8f62', b: '#8f4626', d: '#4a210f', g: '#5ee6c4' },
  { n: 'Bronze', h: '#ffecca', a: '#d9a265', b: '#93602a', d: '#4a2e10', g: '#6fd3ff' },
  { n: 'Silver', h: '#ffffff', a: '#dbe2ec', b: '#8693a9', d: '#414b5d', g: '#5b8cff' },
  { n: 'Gold', h: '#fff7d6', a: '#f5c84c', b: '#b27a10', d: '#573a04', g: '#ff3d63' },
  { n: 'Jade', h: '#e8fff5', a: '#52d9a2', b: '#0e8a62', d: '#05402d', g: '#ffd44d' },
  { n: 'Aqua', h: '#e8fcff', a: '#50cbee', b: '#0e7bae', d: '#053b58', g: '#ffe066' },
  { n: 'Sapphire', h: '#e6edff', a: '#5d84f6', b: '#203ab2', d: '#0b1758', g: '#ffd166' },
  { n: 'Amethyst', h: '#f6eaff', a: '#a86cf2', b: '#5821b8', d: '#280a5e', g: '#7dffd4' },
  { n: 'Rose', h: '#ffeaf5', a: '#f27cb6', b: '#b72a72', d: '#560c33', g: '#ffffff' },
  { n: 'Ruby', h: '#ffe3e3', a: '#ee4f64', b: '#9c0e2a', d: '#460511', g: '#ffd166' },
  { n: 'Platinum', h: '#ffffff', a: '#eef2f8', b: '#a5b3c9', d: '#56637a', g: '#9fd8ff', fx: 'shine' },
  { n: 'Obsidian', h: '#ffe7a3', a: '#4b3b7a', b: '#1b1234', d: '#06030d', g: '#ff4d8d', fx: 'shine', gold: true },
  { n: 'Prism', h: '#ffffff', a: '#ff9bd6', b: '#6b7bff', d: '#23196a', g: '#ffffff', fx: 'prism' },
  { n: 'Cosmic', h: '#ffe9b0', a: '#9265ff', b: '#25104f', d: '#06021a', g: '#fff1c4', fx: 'cosmic', gold: true },
];
BMAT.forEach(m => { m.r = m.h; });
const BCAT_DESC = {
  playtime: n => `Played ${n.toLocaleString()} hour${n === 1 ? '' : 's'} across all your accounts`,
  army: n => `${n} accounts inside a game at the same time`,
  streak: n => `Played ${n} days in a row`,
  explorer: n => `10+ hours played in ${n} different games`,
};
const BG = { st: null, queue: [], showing: false, lastInput: Date.now(), uid: 0, audio: null };
const bDef = id => BG.st?.defs.find(d => d.id === id);
const bMat = d => BMAT[Math.round(d.tier * (BMAT.length - 1) / Math.max(1, d.tiers - 1))];
const bLight = hex => { const n = parseInt(hex.slice(1), 16); return (0.299 * (n >> 16) + 0.587 * (n >> 8 & 255) + 0.114 * (n & 255)) > 165; };
const bCat = c => BG.st?.cats.find(x => x.id === c);
function bLabel(d) {
  const n = d.need;
  if (d.unit === 'h') return n >= 1000 ? `${n / 1000}K h` : `${n}h`;
  if (d.unit === 'x') return `×${n}`;
  if (d.unit === 'd') return `${n}d`;
  return `${n} games`;
}
function bValueText(cat, v) {
  if (cat === 'playtime') return `${Math.floor(v).toLocaleString()}h played`;
  if (cat === 'army') return `best: ${v} in a game at once`;
  if (cat === 'streak') return `best streak: ${v} day${v === 1 ? '' : 's'}`;
  return `${v} game${v === 1 ? '' : 's'} with 10+ hours`;
}

/* ---------------------------------------------------------------- badge art: one bold shape, a thick metal rim,
   a big icon and a number plate. Higher tiers get a heavier rim, a second ring and a glow; the rarest shimmer. */
function poly(n, r1, r2, rot = -90) {
  const pts = [];
  for (let i = 0; i < n * (r2 ? 2 : 1); i++) {
    const r = r2 && i % 2 ? r2 : r1, a = (rot + i * 360 / (n * (r2 ? 2 : 1))) * Math.PI / 180;
    pts.push(`${(60 + r * Math.cos(a)).toFixed(1)},${(60 + r * Math.sin(a)).toFixed(1)}`);
  }
  return `M${pts.join('L')}Z`;
}
const BSHAPE = {
  playtime: poly(6, 54, 0, -90),
  army: 'M60 5 L107 21 V57 C107 88 87 106 60 117 C33 106 13 88 13 57 V21 Z',
  streak: poly(12, 56, 50),
  explorer: poly(8, 58, 46),
};
const BICON = {
  playtime: '<circle cx="60" cy="54" r="19"/><path d="M60 43v11l8 5"/>',
  army: '<path d="M42 68V40l9 8h18l9-8v28c0 8-8 13-18 13s-18-5-18-13z"/><path d="M52 60h.01M68 60h.01" stroke-width="6"/>',
  streak: '<path d="M60 77c-10 0-17-7-17-16 0-11 10-15 12-27 6 5 8 9 8 15 3-2 5-6 5-9 6 6 9 12 9 21 0 9-7 16-17 16z"/>',
  explorer: '<circle cx="60" cy="54" r="19"/><path d="m68 46-5 13-11 4 5-13z"/>',
};
function gemPath(x, y, r) { return `M${x} ${y - r}L${x + r * .9} ${y}L${x} ${y + r}L${x - r * .9} ${y}Z`; }
function badgeSVG(d, locked = false) {
  const id = 'bg' + (++BG.uid), m = bMat(d), f = d.tier / Math.max(1, d.tiers - 1);
  const secret = locked && bCat(d.cat)?.secret;
  const label = secret ? '?' : bLabel(d);
  const fs = label.length > 6 ? 11.5 : label.length > 4 ? 13.5 : 16;
  const pw = label.length * fs * .64 + 24;
  const rim = f >= .66 ? .80 : f >= .33 ? .83 : .86;
  const shape = BSHAPE[d.cat];
  const sc = k => `translate(60 60) scale(${k}) translate(-60 -60)`;
  const trim = m.gold ? '#ffd877' : m.h;                 // obsidian and cosmic get gold trim
  const rays = Array.from({ length: 36 }, (_, i) => { const a = i * 10 * Math.PI / 180; return `M60 56L${(60 + 70 * Math.cos(a)).toFixed(1)} ${(56 + 70 * Math.sin(a)).toFixed(1)}`; }).join('');
  const gems = !locked && f >= .5 ? (f >= .85 ? [[60, 10], [26, 30], [94, 30]] : [[60, 10]]) : [];
  return `<svg class="badge-svg ${m.fx && !locked ? 'fx-' + m.fx : ''} ${locked ? 'locked' : ''}" viewBox="0 0 120 124" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <linearGradient id="${id}r" x1="0" y1="0" x2=".35" y2="1">
        <stop offset="0" stop-color="${m.h}"/><stop offset=".22" stop-color="${m.a}"/><stop offset=".48" stop-color="${m.b}"/>
        <stop offset=".62" stop-color="${m.a}"/><stop offset=".78" stop-color="${m.h}"/><stop offset="1" stop-color="${m.b}"/></linearGradient>
      <radialGradient id="${id}f" cx=".5" cy=".3" r=".75"><stop offset="0" stop-color="${m.a}"/><stop offset=".55" stop-color="${m.b}"/><stop offset="1" stop-color="${m.d}"/></radialGradient>
      <linearGradient id="${id}m" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${m.d}"/><stop offset="1" stop-color="${m.b}"/></linearGradient>
      <linearGradient id="${id}i" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="${m.h}"/></linearGradient>
      <linearGradient id="${id}p" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${m.b}"/><stop offset="1" stop-color="${m.d}"/></linearGradient>
      <linearGradient id="${id}t" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${trim}"/><stop offset=".5" stop-color="${m.b}"/><stop offset="1" stop-color="${trim}"/></linearGradient>
      <radialGradient id="${id}g" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#fff"/><stop offset=".35" stop-color="${m.g}"/><stop offset="1" stop-color="${m.d}"/></radialGradient>
      <linearGradient id="${id}h" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".5"/><stop offset=".45" stop-color="#fff" stop-opacity="0"/></linearGradient>
      <clipPath id="${id}c"><path d="${shape}" transform="${sc(rim)}"/></clipPath>
    </defs>
    ${f >= .66 && !locked ? `<path d="${shape}" fill="none" stroke="url(#${id}t)" stroke-width="1.6" opacity=".8" transform="${sc(1.075)}"/>` : ''}
    <path d="${shape}" fill="${m.d}" transform="translate(0 2.5)" opacity=".55"/>
    <path d="${shape}" fill="url(#${id}r)" stroke="${m.d}" stroke-width="1.2"/>
    <path d="${shape}" fill="none" stroke="rgba(255,255,255,.55)" stroke-width="1" transform="${sc(.975)}"/>
    <path d="${shape}" fill="${m.d}" transform="${sc(rim + .025)}"/>
    <path d="${shape}" fill="url(#${id}f)" transform="${sc(rim)}"/>
    <g clip-path="url(#${id}c)">
      <path d="${rays}" stroke="${m.h}" stroke-opacity=".09" stroke-width="2.4"/>
      ${[18, 26, 34, 42, 50].map(r => `<circle cx="60" cy="56" r="${r}" fill="none" stroke="${m.h}" stroke-opacity=".07" stroke-width="1"/>`).join('')}
      ${m.fx === 'cosmic' && !locked ? [[36, 34], [84, 30], [80, 84], [38, 82], [94, 58], [26, 58], [60, 22], [70, 76]].map(([x, y], i) => `<circle class="b-twinkle" style="--d:${i * .35}s" cx="${x}" cy="${y}" r="${.8 + i % 3 * .5}" fill="#fff"/>`).join('') : ''}
      <rect x="0" y="0" width="120" height="58" fill="url(#${id}h)"/>
      <rect class="b-sweep" x="-70" y="-20" width="18" height="170" fill="#fff" opacity=".28" transform="rotate(22)"/>
    </g>
    <circle cx="60" cy="55" r="27" fill="url(#${id}m)" stroke="url(#${id}t)" stroke-width="2.2"/>
    <circle cx="60" cy="55" r="24.2" fill="none" stroke="rgba(0,0,0,.35)" stroke-width="1"/>
    <g fill="none" stroke="rgba(0,0,0,.45)" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" transform="translate(60 56.5) scale(.86) translate(-60 -54)">${BICON[d.cat]}</g>
    <g fill="none" stroke="url(#${id}i)" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" transform="translate(60 55) scale(.86) translate(-60 -54)">${BICON[d.cat]}</g>
    ${gems.map(([x, y]) => `<g class="b-gem"><path d="${gemPath(x, y, 6.2)}" fill="${m.d}"/><path d="${gemPath(x, y, 5)}" fill="url(#${id}g)"/><path d="M${x - 2.2} ${y - 1.4}l2.2 -2.2" stroke="#fff" stroke-width="1.1" stroke-linecap="round" opacity=".9"/></g>`).join('')}
    <rect x="${60 - pw / 2}" y="92.5" width="${pw}" height="24" rx="7" fill="${m.d}" transform="translate(0 1.5)" opacity=".7"/>
    <rect x="${60 - pw / 2}" y="92" width="${pw}" height="24" rx="7" fill="url(#${id}p)" stroke="url(#${id}t)" stroke-width="2"/>
    <rect x="${60 - pw / 2 + 3}" y="94.5" width="${pw - 6}" height="1.2" rx=".6" fill="#fff" opacity=".35"/>
    <text x="60" y="${104.2 + fs * .36}" text-anchor="middle" font-family="Inter,Segoe UI,sans-serif" font-weight="900" font-size="${fs}" letter-spacing=".2" fill="${m.gold ? '#ffe39a' : '#fff'}" style="paint-order:stroke" stroke="rgba(0,0,0,.25)" stroke-width="1.2">${esc(label)}</text>
  </svg>`;
}

/* ---------------------------------------------------------------- data */
async function loadBadges() {
  const r = await api('badges');
  if (r && r.ok && Array.isArray(r.defs)) BG.st = { pending: [], unlocked: {}, values: {}, ...r };
  return BG.st;
}
const unlockedIds = () => Object.keys(BG.st?.unlocked || {});
function bestOf(cat) {
  const got = BG.st.defs.filter(d => d.cat === cat && BG.st.unlocked[d.id]);
  return got[got.length - 1];
}
const bestIds = () => BG.st.cats.map(c => bestOf(c.id)).filter(Boolean).map(d => d.id);
function nextTier(cat) {
  return BG.st.defs.find(d => d.cat === cat && !BG.st.unlocked[d.id]);
}

/* ---------------------------------------------------------------- sound */
function badgeSound(big) {
  if (S.st.settings.badgeSound === false) return;
  try {
    const ac = BG.audio || (BG.audio = new (window.AudioContext || window.webkitAudioContext)());
    if (ac.state === 'suspended') ac.resume();
    const t0 = ac.currentTime + .02;
    const notes = big ? [523.25, 659.25, 783.99, 1046.5, 1318.5, 1568] : [659.25, 830.61, 987.77, 1318.5];
    notes.forEach((f, i) => {
      const o = ac.createOscillator(), g = ac.createGain();
      o.type = i === notes.length - 1 ? 'sine' : 'triangle';
      o.frequency.value = f;
      const t = t0 + i * .085;
      g.gain.setValueAtTime(0, t);
      g.gain.linearRampToValueAtTime(.11, t + .015);
      g.gain.exponentialRampToValueAtTime(.0008, t + (i === notes.length - 1 ? 1.4 : .45));
      o.connect(g).connect(ac.destination);
      o.start(t); o.stop(t + 1.5);
    });
    // sparkle
    const o = ac.createOscillator(), g = ac.createGain();
    o.type = 'sine'; o.frequency.setValueAtTime(2093, t0 + notes.length * .085); o.frequency.exponentialRampToValueAtTime(3136, t0 + notes.length * .085 + .25);
    g.gain.setValueAtTime(.04, t0 + notes.length * .085); g.gain.exponentialRampToValueAtTime(.0005, t0 + notes.length * .085 + .6);
    o.connect(g).connect(ac.destination); o.start(t0 + notes.length * .085); o.stop(t0 + 1.6);
  } catch (e) { /* no audio, no problem */ }
}

/* ---------------------------------------------------------------- unlock popups (wait until you're actually there) */
function canCelebrate() {
  return !document.hidden && document.hasFocus() && Date.now() - BG.lastInput < 30000
    && !BG.showing && !$('#modal').classList.contains('on') && !$('.tour-ov, .tour-offer')
    && !document.body.classList.contains('mini') && !document.body.classList.contains('locked') && S.st;
}
function tryCelebrate() {
  if (!BG.queue.length || !canCelebrate()) return;
  const all = BG.queue.splice(0);
  // only the highest new tier of each category gets a popup; the tiers it skipped are marked as seen too
  const top = {};
  all.forEach(id => { const d = bDef(id); if (d && (!top[d.cat] || d.tier > top[d.cat].tier)) top[d.cat] = d; });
  const batch = Object.values(top).sort((a, b) => a.tier / a.tiers - b.tier / b.tiers).map(d => d.id);
  const skipped = all.filter(id => !batch.includes(id));
  if (skipped.length) api('badges_seen', skipped);
  BG.skipped = {};
  all.forEach(id => { const d = bDef(id); if (d) BG.skipped[d.cat] = (BG.skipped[d.cat] || 0) + 1; });
  if (batch.length) celebrateOne(batch, 0);
}
async function fetchPending() {
  await loadBadges();
  if (!BG.st) return;
  for (const id of BG.st.pending) if (!BG.queue.includes(id) && bDef(id)) BG.queue.push(id);
  tryCelebrate();
  refreshBadgeViews();
}
['mousemove', 'mousedown', 'keydown', 'wheel', 'touchstart'].forEach(ev => window.addEventListener(ev, () => {
  const idle = Date.now() - BG.lastInput > 30000;
  BG.lastInput = Date.now();
  if (BG.queue.length && (idle || ev !== 'mousemove')) setTimeout(tryCelebrate, idle ? 450 : 0);
  else if (BG.queue.length) tryCelebrate();
}, { passive: true, capture: true }));
window.addEventListener('focus', () => setTimeout(tryCelebrate, 400));
document.addEventListener('visibilitychange', () => { if (!document.hidden) setTimeout(tryCelebrate, 500); });
setInterval(tryCelebrate, 3000);

function popShell(inner, mat) {
  let el = $('#badgePop');
  if (!el) { el = document.createElement('div'); el.id = 'badgePop'; document.body.append(el); }
  el.style.setProperty('--ma', mat.a); el.style.setProperty('--mb', mat.b); el.style.setProperty('--mr', mat.r);
  el.style.setProperty('--mt', bLight(mat.a) && bLight(mat.b) ? '#1b2235' : '#fff');
  el.innerHTML = `<div class="bp-rays"></div><div class="bp-flash"></div><div class="bp-burst"></div>${inner}`;
  el.className = 'on';
  BG.showing = true;
  return el;
}
function burst(el, mat, n = 46) {
  const b = $('.bp-burst', el);
  const cols = [mat.a, mat.b, mat.r, '#ffffff', '#ffd877'];
  const shapes = ['♡', '✦', '✧', '⋆', ''];
  for (let i = 0; i < n; i++) {
    const p = document.createElement('i');
    const ang = Math.random() * Math.PI * 2, dist = 140 + Math.random() * 260;
    const sh = shapes[i % shapes.length];
    p.textContent = sh;
    p.className = sh ? 'sym' : 'dot';
    p.style.cssText = `--x:${Math.cos(ang) * dist}px;--y:${Math.sin(ang) * dist - 60}px;--r:${Math.random() * 720 - 360}deg;--c:${cols[i % cols.length]};--d:${Math.random() * .25}s;--s:${.6 + Math.random() * .9}`;
    b.append(p);
  }
}
function closePop(ids) {
  const el = $('#badgePop'); if (!el) return;
  el.classList.add('out');
  setTimeout(() => { el.className = ''; el.innerHTML = ''; BG.showing = false; setTimeout(tryCelebrate, 300); }, 380);
  if (ids && ids.length) api('badges_seen', ids);
}
function celebrateOne(batch, i, replay) {
  const d = bDef(batch[i]); if (!d) return closePop(batch);
  const m = bMat(d), cat = bCat(d.cat), nx = BG.st.defs.find(x => x.cat === d.cat && x.tier === d.tier + 1);
  const v = BG.st.values[d.cat];
  const prog = nx ? Math.min(100, Math.round((v - d.need) / Math.max(1e-9, nx.need - d.need) * 100)) : 100;
  const inShow = (S.st.settings.badgeShowcase || []).includes(d.id);
  const el = popShell(`<div class="bp-card">
      <div class="bp-kicker">${replay ? 'Your badge' : (cat.secret ? 'Secret badge unlocked!' : 'Badge unlocked!')}</div>
      <div class="bp-badge">${badgeSVG(d)}</div>
      <h2 class="bp-name">${esc(d.name)}</h2>
      <div class="bp-cat"><span>${esc(cat.title)}</span> · Tier ${d.tier + 1} of ${d.tiers} · <b style="color:${m.a}">${m.n}</b></div>
      ${!replay && (BG.skipped?.[d.cat] || 0) > 1 ? `<div class="bp-jump">${ic('rocket')}+${BG.skipped[d.cat]} tiers at once</div>` : ''}
      <p class="bp-desc">${BCAT_DESC[d.cat](d.need)}</p>
      ${nx ? `<div class="bp-next"><div class="bp-next-t"><span>Next: <b>${esc(nx.name)}</b> at ${bLabel(nx)}</span><span>${prog}%</span></div><div class="bp-next-bar"><i style="--w:${prog}%"></i></div></div>`
          : `<div class="bp-next done">${ic('trophy')}Highest tier reached. Legendary.</div>`}
      <div class="bp-acts"><button class="btn" id="bpShow" ${inShow ? 'disabled' : ''}>${ic('star')}${inShow ? 'On your Home' : 'Show on Home'}</button>
        <button class="btn primary" id="bpOk">${i < batch.length - 1 ? `Next (${i + 2}/${batch.length})` : 'Nice!'}</button></div>
    </div>`, m);
  if (!replay) { burst(el, m); setTimeout(() => badgeSound(false), 260); }
  else burst(el, m, 18);
  $('#bpOk').onclick = () => {
    if (i < batch.length - 1) { api('badges_seen', [batch[i]]); celebrateOne(batch, i + 1, replay); }
    else closePop(replay ? [] : [batch[i]]);
  };
  $('#bpShow').onclick = () => { addToShowcase(d.id); $('#bpShow').disabled = true; $('#bpShow').innerHTML = `${ic('check')}On your Home`; };
  el.onclick = e => { if (e.target === el || e.target.classList.contains('bp-rays')) $('#bpOk').click(); };
}
/* ---------------------------------------------------------------- showcase (always shows your best tier of each picked category) */
function showcaseCats() {
  const cats = [];
  for (const id of S.st.settings.badgeShowcase || []) { const c = id.split('-')[0]; if (!cats.includes(c) && bestOf(c)) cats.push(c); }
  return cats.slice(0, 3);
}
function addToShowcase(id) {
  const c = id.split('-')[0];
  let cats = showcaseCats().filter(x => x !== c);
  if (cats.length >= 3) cats = cats.slice(1);
  cats.push(c);
  saveShowcase(cats.map(x => bestOf(x).id));
}
function saveShowcase(ids) {
  S.st.settings.badgeShowcase = ids;
  api('save_settings', { badgeShowcase: ids });
  refreshBadgeViews();
}
function showcaseHTML(cls = '') {
  const cats = showcaseCats();
  const slots = [0, 1, 2].map(i => {
    const d = cats[i] && bestOf(cats[i]);
    return d ? `<button class="bs-slot has" style="--i:${i};--ma:${bMat(d).a};--mb:${bMat(d).b}" data-id="${d.id}" title="${esc(d.name)} · ${esc(bCat(d.cat).title)}">${badgeSVG(d)}<span class="bs-name">${esc(d.name)}</span></button>`
      : `<button class="bs-slot empty" style="--i:${i}" title="${unlockedIds().length ? 'Pick a badge to show' : 'Play to unlock badges'}">${ic('plus')}</button>`;
  }).join('');
  return `<div class="bs ${cls}"><div class="bs-slots">${slots}</div></div>`;
}
function wireShowcase(root) {
  $$('.bs-slot', root).forEach(b => b.onclick = e => {
    e.stopPropagation();
    if (b.classList.contains('has')) celebrateOne([b.dataset.id], 0, true);
    else showcasePicker();
  });
}
function showcasePicker() {
  const got = bestIds().map(bDef);
  let sel = showcaseCats();
  modal(`<div class="sp"><h3>Your showcase</h3><p>Pick up to 3 to show on Home. Each one shows your best tier and upgrades by itself when you unlock a higher one.</p>
    ${got.length ? `<div class="sp-grid">${got.map(d => `<button class="sp-b" data-cat="${d.cat}" title="${esc(d.name)}">${badgeSVG(d)}<b>${esc(d.name)}</b><small>${esc(bCat(d.cat).title)}</small><span class="sp-n"></span></button>`).join('')}</div>`
      : `<div class="empty" style="padding:24px"><b>No badges yet</b><p class="muted">Play for an hour and your first one unlocks ♡</p></div>`}
    <div class="acts"><button class="btn" id="spCancel">Cancel</button><button class="btn primary" id="spSave">Save</button></div></div>`);
  $('#modal .box').classList.add('sp-box');
  const paint = () => $$('.sp-b').forEach(b => { const k = sel.indexOf(b.dataset.cat); b.classList.toggle('on', k >= 0); $('.sp-n', b).textContent = k >= 0 ? k + 1 : ''; });
  $$('.sp-b').forEach(b => b.onclick = () => {
    const c = b.dataset.cat, k = sel.indexOf(c);
    if (k >= 0) sel.splice(k, 1); else { if (sel.length >= 3) sel.shift(); sel.push(c); }
    paint();
  });
  paint();
  $('#spCancel').onclick = closeModal;
  $('#spSave').onclick = () => { saveShowcase(sel.map(c => bestOf(c).id)); closeModal(); toast('Showcase saved ✧', 'ok'); };
}
function homeShowcase() {
  const hero = $('#page-home .hero');
  if (!hero || !BG.st) return;
  $('.bs', hero)?.remove();
  const acts = $('.actions', hero);
  acts.insertAdjacentHTML('beforebegin', showcaseHTML('in-hero'));
  wireShowcase(hero);
}

/* ---------------------------------------------------------------- Badges page: one trophy per category */
async function renderBadges(animate) {
  const pg = $('#page-badges');
  if (!BG.st) { pg.innerHTML = `<div class="card empty"><span class="spin"></span></div>`; await loadBadges(); }
  const st = BG.st; if (!st) return;
  const total = st.defs.length, got = unlockedIds().length;
  const cards = st.cats.map((c, ci) => {
    const defs = st.defs.filter(d => d.cat === c.id);
    const best = bestOf(c.id), nx = nextTier(c.id), v = st.values[c.id];
    const shown = best || defs[0];
    const m = bMat(shown);
    const hidden = c.secret && !best;
    const from = best ? best.need : 0;
    const prog = nx ? Math.max(0, Math.min(100, (v - from) / (nx.need - from) * 100)) : 100;
    const pips = defs.map(d => `<i class="${st.unlocked[d.id] ? 'on' : ''} ${best && d.id === best.id ? 'cur' : ''}" title="${hidden ? '???' : `${esc(d.name)} · ${bLabel(d)}`}"></i>`).join('');
    return `<div class="card tc ${best ? 'has' : 'none'} ${hidden ? 'secret' : ''}" style="--i:${ci + 1};--ma:${m.a};--mb:${m.b};--mr:${m.r}">
      <div class="tc-top"><span class="tc-cat">${hidden ? 'Secret' : esc(c.title)}</span>
        <span class="tc-tier">${best ? `Tier <b>${best.tier + 1}</b> / ${defs.length}` : 'Locked'}</span></div>
      <button class="tc-badge" data-id="${shown.id}" ${best ? '' : 'disabled'}>${badgeSVG(shown, !best)}</button>
      <div class="tc-name">${hidden ? '???' : best ? esc(best.name) : 'Not unlocked yet'}</div>
      <div class="tc-sub">${hidden ? 'Keep exploring different games…' : best ? `${m.n} · ${esc(BCAT_DESC[c.id](best.need))}` : esc(c.desc)}</div>
      <div class="tc-pips">${pips}</div>
      ${nx ? `<div class="tc-next">
          ${hidden ? '' : `<div class="tc-ghost" title="${esc(nx.name)}">${badgeSVG(nx, true)}</div>`}
          <div class="grow"><div class="tc-next-t"><span>${hidden ? 'Next' : `Next: <b>${esc(nx.name)}</b>`}</span><span>${hidden ? '' : esc(bLabel(nx))}</span></div>
            <div class="bp-next-bar"><i style="--w:${prog}%"></i></div>
            <small>${hidden ? '' : esc(bValueText(c.id, v)) + ' · '}${Math.floor(prog)}% there</small></div></div>`
        : `<div class="tc-max">${ic('trophy')}Maxed out. Nothing left to unlock.</div>`}
    </div>`;
  }).join('');
  pg.innerHTML = `<div class="${stag(animate)}">
    <div class="card bh" style="--i:0">
      <div class="bh-txt"><span class="tc-cat">Trophy room</span><h2>${got} <small>/ ${total} badges</small></h2>
        <div class="bh-total"><i style="--w:${got / total * 100}%"></i></div>
        <div class="bh-opts"><button class="btn sm" id="bhPick">${ic('star')}Edit showcase</button>
        <span class="bh-sound">${switchHTML('bhSound', S.st.settings.badgeSound !== false)}<span>Unlock sound</span></span></div></div>
      <div class="bh-show"><small>On your Home</small>${showcaseHTML('in-page')}</div>
    </div>
    <div class="tc-grid">${cards}</div>
  </div>`;
  wireShowcase(pg);
  $('#bhPick').onclick = showcasePicker;
  const sw = $('#bhSound'); if (sw) sw.onchange = e => { S.st.settings.badgeSound = e.target.checked; api('save_settings', { badgeSound: e.target.checked }); if (e.target.checked) badgeSound(false); };
  $$('.tc-badge:not([disabled])', pg).forEach(b => b.onclick = () => celebrateOne([b.dataset.id], 0, true));
}

function refreshBadgeViews() {
  if (S.page === 'home') homeShowcase();
  if (S.page === 'badges' && !BG.showing) renderBadges(false);
}

/* ---------------------------------------------------------------- hooks */
(function hook() {
  const home = renderHome;
  renderHome = function (...a) { home(...a); homeShowcase(); };
  RENDER.badges = renderBadges;
  TITLES.badges = 'Badges';
  for (const side of ['alts', 'purrfect']) {
    const nav = NAV[side];
    if (!nav.some(n => n[0] === 'badges')) nav.splice(nav.findIndex(n => n[0] === 'stats') + 1, 0, ['badges', 'trophy', 'Badges']);
  }
  const push = window.rocat.push;
  window.rocat.push = msg => { push(msg); if (msg.kind === 'badge') fetchPending(); };
  const boot = window.afterBoot;
  window.afterBoot = async function () {
    if (boot) await boot();
    await fetchPending();
    if (S.page === 'home') homeShowcase();
  };
})();
