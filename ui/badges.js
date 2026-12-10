/* ROcat badges: tiered badge art, satisfying unlock popups, the Badges page and a 3-badge showcase on Home */
'use strict';

/* ---------------------------------------------------------------- materials (low tier -> high tier) */
const BMAT = [
  { n: 'Copper', a: '#e7a37a', b: '#9a4f2c', r: '#ffd2b3' },
  { n: 'Bronze', a: '#f2c27b', b: '#a8642b', r: '#ffe3b8' },
  { n: 'Silver', a: '#f4f7fc', b: '#8c9ab1', r: '#ffffff' },
  { n: 'Gold', a: '#ffe98a', b: '#d98d14', r: '#fff6c8' },
  { n: 'Mint', a: '#a6ffd8', b: '#14a37a', r: '#dbfff0' },
  { n: 'Aqua', a: '#9ef0ff', b: '#1689c9', r: '#dcfbff' },
  { n: 'Sapphire', a: '#9db9ff', b: '#2a45d6', r: '#dfe7ff' },
  { n: 'Amethyst', a: '#e0b8ff', b: '#7432db', r: '#f1e1ff' },
  { n: 'Rose', a: '#ffc4e2', b: '#de3d8c', r: '#ffe6f2' },
  { n: 'Ruby', a: '#ff9e9e', b: '#bd1236', r: '#ffd9d9' },
  { n: 'Platinum', a: '#ffffff', b: '#a9bdd8', r: '#ffffff', fx: 'shine' },
  { n: 'Obsidian', a: '#7c66b8', b: '#120a26', r: '#ffd877', fx: 'shine' },
  { n: 'Prism', a: '#ff8ad8', b: '#5b8cff', r: '#ffffff', fx: 'prism' },
  { n: 'Cosmic', a: '#b48cff', b: '#0c0630', r: '#ffe8a3', fx: 'cosmic' },
];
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

/* ---------------------------------------------------------------- badge art */
function poly(n, r1, r2, rot = -90) {
  const pts = [];
  for (let i = 0; i < n * (r2 ? 2 : 1); i++) {
    const r = r2 && i % 2 ? r2 : r1, a = (rot + i * 360 / (n * (r2 ? 2 : 1))) * Math.PI / 180;
    pts.push(`${(60 + r * Math.cos(a)).toFixed(1)},${(60 + r * Math.sin(a)).toFixed(1)}`);
  }
  return `M${pts.join('L')}Z`;
}
const BSHAPE = {
  playtime: poly(6, 54),
  army: 'M60 6 L106 22 V58 C106 88 86 106 60 116 C34 106 14 88 14 58 V22 Z',
  streak: poly(16, 55, 50),
  explorer: poly(8, 57, 43, -90),
};
const BICON = {
  playtime: '<circle cx="60" cy="56" r="17"/><path d="M60 46v10l7 5"/>',
  army: '<path d="M44 66V44l8 7h16l8-7v22c0 7-7 12-16 12s-16-5-16-12z"/><path d="M53 60h.01M67 60h.01" stroke-width="5"/><path d="M58 66h4"/>',
  streak: '<path d="M60 76c-9 0-15-6-15-14 0-10 9-13 11-24 5 4 7 8 7 13 3-2 4-5 4-8 5 5 8 11 8 18 0 9-6 15-15 15z"/>',
  explorer: '<circle cx="60" cy="56" r="17"/><path d="m67 49-4 11-10 4 4-11z"/>',
};
function badgeSVG(d, locked = false) {
  const id = 'bg' + (++BG.uid), m = bMat(d), f = d.tier / Math.max(1, d.tiers - 1);
  const label = locked && bCat(d.cat)?.secret && !BG.st.values[d.cat] ? '???' : bLabel(d);
  const fs = label.length > 6 ? 11 : label.length > 4 ? 13 : 15;
  const stars = f >= .34 ? `<g class="b-stars" fill="${m.r}">${[[22, 22], [98, 22]].map(([x, y]) => `<path d="${starPath(x, y, f >= .6 ? 7 : 5)}"/>`).join('')}${f >= .8 ? `<path d="${starPath(60, 3, 7)}"/>` : ''}</g>` : '';
  const wings = f >= .55 ? `<g class="b-wings" fill="none" stroke="${m.r}" stroke-width="3" stroke-linecap="round" opacity=".9">
      ${[0, 1, 2].map(i => `<path d="M${14 - i * 5} ${74 - i * 13} q-10 -6 -8 -16"/><path d="M${106 + i * 5} ${74 - i * 13} q10 -6 8 -16"/>`).join('')}</g>` : '';
  return `<svg class="badge-svg ${m.fx ? 'fx-' + m.fx : ''} ${locked ? 'locked' : ''}" viewBox="-14 -6 148 132" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <linearGradient id="${id}a" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${m.a}"/><stop offset="1" stop-color="${m.b}"/></linearGradient>
      <linearGradient id="${id}r" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${m.r}"/><stop offset=".5" stop-color="${m.a}"/><stop offset="1" stop-color="${m.b}"/></linearGradient>
      <radialGradient id="${id}s" cx=".3" cy=".2" r=".8"><stop offset="0" stop-color="#fff" stop-opacity=".55"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/></radialGradient>
      <clipPath id="${id}c"><path d="${BSHAPE[d.cat]}"/></clipPath>
    </defs>
    ${wings}
    <path d="${BSHAPE[d.cat]}" fill="url(#${id}r)"/>
    <g clip-path="url(#${id}c)">
      <path d="${BSHAPE[d.cat]}" fill="url(#${id}a)" transform="translate(60 60) scale(.88) translate(-60 -60)"/>
      ${m.fx === 'cosmic' ? [[34, 40], [82, 34], [74, 84], [42, 80], [92, 64], [28, 62]].map(([x, y], i) => `<circle class="b-twinkle" style="--d:${i * .4}s" cx="${x}" cy="${y}" r="${1 + i % 2}" fill="#fff"/>`).join('') : ''}
      <path d="${BSHAPE[d.cat]}" fill="url(#${id}s)"/>
      <rect class="b-sweep" x="-60" y="-10" width="26" height="150" fill="#fff" opacity=".35" transform="rotate(20)"/>
    </g>
    <circle cx="60" cy="56" r="26" fill="rgba(0,0,0,.22)" stroke="rgba(255,255,255,.45)" stroke-width="2"/>
    <g fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" stroke-linejoin="round">${BICON[d.cat]}</g>
    ${stars}
    <rect x="${60 - (label.length * fs * .34 + 10)}" y="88" width="${label.length * fs * .68 + 20}" height="22" rx="11" fill="${m.b}" stroke="${m.r}" stroke-width="2"/>
    <text x="60" y="${99.5 + fs * .35}" text-anchor="middle" font-family="Inter,Segoe UI,sans-serif" font-weight="800" font-size="${fs}" fill="${bLight(m.b) ? '#1b2235' : '#fff'}">${esc(label)}</text>
    ${locked ? '<g class="b-lock"><circle cx="96" cy="20" r="13" fill="#0b1020" stroke="rgba(255,255,255,.35)" stroke-width="2"/><rect x="90" y="19" width="12" height="9" rx="2" fill="#cfd6e6"/><path d="M92.5 19v-3a3.5 3.5 0 0 1 7 0v3" stroke="#cfd6e6" stroke-width="2.2" fill="none"/></g>' : ''}
  </svg>`;
}
function starPath(x, y, r) {
  const pts = [];
  for (let i = 0; i < 8; i++) { const rr = i % 2 ? r * .4 : r, a = (-90 + i * 45) * Math.PI / 180; pts.push(`${(x + rr * Math.cos(a)).toFixed(1)},${(y + rr * Math.sin(a)).toFixed(1)}`); }
  return `M${pts.join('L')}Z`;
}

/* ---------------------------------------------------------------- data */
async function loadBadges() {
  const r = await api('badges');
  if (r && r.ok && Array.isArray(r.defs)) BG.st = { pending: [], unlocked: {}, values: {}, ...r };
  return BG.st;
}
const unlockedIds = () => Object.keys(BG.st?.unlocked || {});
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
  const batch = BG.queue.splice(0);
  if (batch.length > 3) celebrateMany(batch);
  else celebrateOne(batch, 0);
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
  const m = bMat(d), cat = bCat(d.cat), nx = nextTier(d.cat);
  const v = BG.st.values[d.cat];
  const prog = nx ? Math.min(100, Math.round((v - d.need) / Math.max(1e-9, nx.need - d.need) * 100)) : 100;
  const inShow = (S.st.settings.badgeShowcase || []).includes(d.id);
  const el = popShell(`<div class="bp-card">
      <div class="bp-kicker">${replay ? 'Your badge' : (cat.secret ? 'Secret badge unlocked!' : 'Badge unlocked!')}</div>
      <div class="bp-badge">${badgeSVG(d)}</div>
      <h2 class="bp-name">${esc(d.name)}</h2>
      <div class="bp-cat"><span>${esc(cat.title)}</span> · Tier ${d.tier + 1} of ${d.tiers} · <b style="color:${m.a}">${m.n}</b></div>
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
function celebrateMany(batch) {
  const defs = batch.map(bDef).filter(Boolean);
  const best = {};
  defs.forEach(d => { if (!best[d.cat] || d.tier > best[d.cat].tier) best[d.cat] = d; });
  const top = Object.values(best).sort((a, b) => b.tier / b.tiers - a.tier / a.tiers)[0];
  const m = bMat(top);
  const el = popShell(`<div class="bp-card many">
      <div class="bp-kicker">Look at you go!</div>
      <h2 class="bp-name">${defs.length} badges unlocked</h2>
      <p class="bp-desc">Earned from everything you've played so far ✧</p>
      <div class="bp-grid">${defs.map((d, k) => `<div class="bp-g ${best[d.cat] === d ? 'best' : ''}" style="--i:${k}" title="${esc(d.name)}">${badgeSVG(d)}<small>${esc(d.name)}</small></div>`).join('')}</div>
      <div class="bp-acts"><button class="btn" id="bpPick">${ic('star')}Pick showcase</button><button class="btn primary" id="bpOk">Awesome!</button></div>
    </div>`, m);
  burst(el, m, 70);
  setTimeout(() => badgeSound(true), 220);
  $('#bpOk').onclick = () => closePop(batch);
  $('#bpPick').onclick = () => { closePop(batch); setTimeout(showcasePicker, 420); };
}

/* ---------------------------------------------------------------- showcase */
function addToShowcase(id) {
  let sc = (S.st.settings.badgeShowcase || []).filter(x => x !== id);
  if (sc.length >= 3) sc = sc.slice(1);
  sc.push(id);
  saveShowcase(sc);
}
function saveShowcase(sc) {
  S.st.settings.badgeShowcase = sc;
  api('save_settings', { badgeShowcase: sc });
  refreshBadgeViews();
}
function showcaseHTML(cls = '') {
  const sc = (S.st.settings.badgeShowcase || []).filter(id => BG.st?.unlocked[id]);
  const slots = [0, 1, 2].map(i => {
    const d = bDef(sc[i]);
    return d ? `<button class="bs-slot has" style="--i:${i};--ma:${bMat(d).a};--mb:${bMat(d).b}" data-id="${d.id}" title="${esc(d.name)} · ${esc(bCat(d.cat).title)}">${badgeSVG(d)}<span class="bs-name">${esc(d.name)}</span></button>`
      : `<button class="bs-slot empty" style="--i:${i}" title="${unlockedIds().length ? 'Pick a badge to show' : 'Play to unlock badges'}">${ic('plus')}</button>`;
  }).join('');
  return `<div class="bs ${cls}"><div class="bs-slots">${slots}</div></div>`;
}
function wireShowcase(root) {
  $$('.bs-slot', root).forEach(b => b.onclick = e => {
    e.stopPropagation();
    if (b.classList.contains('has') && !e.shiftKey) celebrateOne([b.dataset.id], 0, true);
    else showcasePicker();
  });
}
function showcasePicker() {
  const got = BG.st.defs.filter(d => BG.st.unlocked[d.id]).sort((a, b) => b.tier / b.tiers - a.tier / a.tiers);
  let sel = (S.st.settings.badgeShowcase || []).filter(id => BG.st.unlocked[id]);
  modal(`<div class="sp"><h3>Your showcase</h3><p>Pick up to 3 badges to show on Home. They show in the order you pick them.</p>
    ${got.length ? `<div class="sp-grid">${got.map(d => `<button class="sp-b" data-id="${d.id}" title="${esc(d.name)}">${badgeSVG(d)}<small>${esc(d.name)}</small><span class="sp-n"></span></button>`).join('')}</div>`
      : `<div class="empty" style="padding:24px"><b>No badges yet</b><p class="muted">Play a little and your first one unlocks after an hour ♡</p></div>`}
    <div class="acts"><button class="btn" id="spClear">Clear</button><button class="btn" id="spCancel">Cancel</button><button class="btn primary" id="spSave">Save</button></div></div>`);
  $('#modal .box').classList.add('sp-box');
  const paint = () => $$('.sp-b').forEach(b => { const k = sel.indexOf(b.dataset.id); b.classList.toggle('on', k >= 0); $('.sp-n', b).textContent = k >= 0 ? k + 1 : ''; });
  $$('.sp-b').forEach(b => b.onclick = () => {
    const id = b.dataset.id, k = sel.indexOf(id);
    if (k >= 0) sel.splice(k, 1); else { if (sel.length >= 3) sel.shift(); sel.push(id); }
    paint();
  });
  paint();
  $('#spClear').onclick = () => { sel = []; paint(); };
  $('#spCancel').onclick = closeModal;
  $('#spSave').onclick = () => { saveShowcase(sel); closeModal(); toast('Showcase saved ✧', 'ok'); };
}
function homeShowcase() {
  const hero = $('#page-home .hero');
  if (!hero || !BG.st) return;
  $('.bs', hero)?.remove();
  const acts = $('.actions', hero);
  acts.insertAdjacentHTML('beforebegin', showcaseHTML('in-hero'));
  wireShowcase(hero);
}

/* ---------------------------------------------------------------- Badges page */
async function renderBadges(animate) {
  const pg = $('#page-badges');
  if (!BG.st) { pg.innerHTML = `<div class="card empty"><span class="spin"></span></div>`; await loadBadges(); }
  const st = BG.st; if (!st) return;
  const total = st.defs.length, got = unlockedIds().length;
  const pctDone = Math.round(got / total * 100);
  const cats = st.cats.map((c, ci) => {
    const defs = st.defs.filter(d => d.cat === c.id);
    const have = defs.filter(d => st.unlocked[d.id]).length;
    const v = st.values[c.id], nx = nextTier(c.id), prev = [...defs].reverse().find(d => st.unlocked[d.id]);
    const from = prev ? prev.need : 0;
    const prog = nx ? Math.max(0, Math.min(100, (v - from) / (nx.need - from) * 100)) : 100;
    const hidden = c.secret && !have;
    const body = hidden
      ? `<div class="bc-secret">${badgeSVG(defs[0], true)}<div><b>Secret badge</b><p class="muted">Nobody knows how to unlock this one... keep exploring different games and it might find you ✧</p></div></div>`
      : `<div class="bc-grid">${defs.map((d, k) => {
          const on = !!st.unlocked[d.id];
          return `<button class="bc-b ${on ? 'on' : ''}" style="--i:${k}" data-id="${d.id}" title="${on ? `Unlocked ${new Date(st.unlocked[d.id] * 1000).toLocaleDateString()}` : esc(BCAT_DESC[d.cat](d.need))}">
            ${badgeSVG(d, !on)}<b>${on || !c.secret ? esc(d.name) : '???'}</b></button>`;
        }).join('')}</div>`;
    return `<div class="card pad bc" style="--i:${ci + 1}">
      <div class="bc-head"><div><b>${c.secret && !have ? '???' : esc(c.title)}</b><small class="muted">${hidden ? 'Secret' : esc(c.desc)}</small></div>
        <span class="chip">${have} / ${defs.length}</span></div>
      ${hidden ? '' : `<div class="bc-prog"><div class="bc-prog-t"><span>${esc(bValueText(c.id, v))}</span><span>${nx ? `next: <b>${esc(nx.name)}</b> at ${bLabel(nx)}` : 'all tiers unlocked ✧'}</span></div><div class="bp-next-bar"><i style="--w:${prog}%"></i></div></div>`}
      ${body}</div>`;
  }).join('');
  pg.innerHTML = `<div class="${stag(animate)}">
    <div class="card bh" style="--i:0">
      <div class="bh-ring" style="--p:${pctDone}"><div><b>${got}</b><small>of ${total}</small></div></div>
      <div class="bh-txt"><h2>Badges</h2><p class="muted">Unlock them by playing. Higher tiers get rarer materials, from copper all the way to cosmic.</p>
        <div class="bh-opts"><button class="btn sm" id="bhPick">${ic('star')}Edit showcase</button>
        <span class="bh-sound">${switchHTML("bhSound", S.st.settings.badgeSound !== false)}<span>Unlock sound</span></span></div></div>
      ${showcaseHTML('in-page')}
    </div>
    ${cats}
  </div>`;
  wireShowcase(pg);
  $('#bhPick').onclick = showcasePicker;
  const sw = $('#bhSound'); if (sw) sw.onchange = e => { S.st.settings.badgeSound = e.target.checked; api('save_settings', { badgeSound: e.target.checked }); if (e.target.checked) badgeSound(false); };
  $$('.bc-b', pg).forEach(b => b.onclick = () => {
    const d = bDef(b.dataset.id);
    if (st.unlocked[d.id]) return celebrateOne([d.id], 0, true);
    const c = bCat(d.cat), v = st.values[d.cat];
    modal(`<div class="bl"><div class="bl-badge">${badgeSVG(d, true)}</div><h3>${c.secret ? '???' : esc(d.name)}</h3>
      <p>${esc(BCAT_DESC[d.cat](d.need))}</p><div class="bp-next-bar"><i style="--w:${Math.min(100, v / d.need * 100)}%"></i></div>
      <small class="muted">${esc(bValueText(d.cat, v))} · ${Math.min(100, Math.floor(v / d.need * 100))}% there</small>
      <div class="acts"><button class="btn primary" onclick="closeModal()">OK</button></div></div>`);
  });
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
