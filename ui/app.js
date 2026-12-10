/* ROcat UI */
'use strict';

const S = { st: null, page: 'home', sel: new Set(), presetId: null, profileId: null, search: '', drawerId: null };

/* ------------------------------------------------------------ icons */
const ICONS = {
  home: '<path d="m3 10 9-7 9 7v10a2 2 0 0 1-2 2h-4v-7H9v7H5a2 2 0 0 1-2-2z"/>',
  users: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>',
  layers: '<path d="m12 2 10 5-10 5L2 7z"/><path d="m2 17 10 5 10-5"/><path d="m2 12 10 5 10-5"/>',
  zap: '<path d="M13 2 3 14h9l-1 8 10-12h-9z"/>',
  cog: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',
  min: '<path d="M5 12h14"/>', max: '<rect x="5" y="5" width="14" height="14" rx="2"/>', x: '<path d="M18 6 6 18M6 6l12 12"/>',
  play: '<path d="M7 4v16l13-8z"/>',
  lock: '<rect x="4" y="11" width="16" height="10" rx="2.5"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
  eye: '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  swap: '<path d="m16 3 4 4-4 4M20 7H4M8 21l-4-4 4-4M4 17h16"/>',
  edit: '<path d="M12 20h9M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
  chevron: '<path d="m6 9 6 6 6-6"/>', stop: '<rect x="6" y="6" width="12" height="12" rx="2"/>',
  plus: '<path d="M12 5v14M5 12h14"/>', check: '<path d="M20 6 9 17l-5-5"/>', search: '<circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/>',
  grid: '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
  power: '<path d="M18.4 6.6a9 9 0 1 1-12.8 0M12 2v10"/>', copy: '<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
  trash: '<path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6"/>', reset: '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/>',
  dots: '<circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/><circle cx="5" cy="12" r="1"/>',
  globe: '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15 15 0 0 1 0 20 15 15 0 0 1 0-20"/>',
  key: '<circle cx="7.5" cy="15.5" r="5.5"/><path d="m21 2-9.6 9.6M15.5 7.5l3 3L22 7l-3-3"/>',
  image: '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-5-5L5 21"/>',
  cpu: '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 14h3M1 9h3M1 14h3"/>',
  mem: '<path d="M6 19v-3M10 19v-3M14 19v-3M18 19v-3M8 11V9M16 11V9M12 11V9M2 15h20M2 7a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v12H2z"/>',
  window: '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="M2 9h20"/>',
  flag: '<path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1zM4 22v-7"/>',
  palette: '<circle cx="13.5" cy="6.5" r="1"/><circle cx="17.5" cy="10.5" r="1"/><circle cx="8.5" cy="7.5" r="1"/><circle cx="6.5" cy="12.5" r="1"/><path d="M12 2a10 10 0 0 0 0 20c.9 0 1.6-.7 1.6-1.7 0-.4-.2-.8-.4-1.1-.3-.3-.4-.7-.4-1.1 0-.9.7-1.7 1.7-1.7h2A5.6 5.6 0 0 0 22 11c0-5-4.5-9-10-9"/>',
  rocket: '<path d="M4.5 16.5c-1.5 1.3-2 5-2 5s3.7-.5 5-2c.7-.8.7-2.1-.1-2.9a2.2 2.2 0 0 0-2.9-.1M12 15l-3-3a22 22 0 0 1 2-4A12.9 12.9 0 0 1 22 2c0 2.7-.8 7.5-6 11a22.4 22.4 0 0 1-4 2"/><path d="M9 12H4s.6-3 2-4c1.6-1.1 5 0 5 0M12 15v5s3-.6 4-2c1.1-1.6 0-5 0-5"/>',
  activity: '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>', folder: '<path d="M4 20h16a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-8L10 4H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2"/>',
  user: '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>', refresh: '<path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/>',
  cloudIc: '<path d="M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z"/>',
  pointer: '<path d="m4 4 7.07 17 2.51-7.39L21 11.07z"/>',
  type: '<path d="M4 7V4h16v3M9 20h6M12 4v16"/>',
  volume: '<path d="M11 5 6 9H2v6h4l5 4zM15.54 8.46a5 5 0 0 1 0 7.07M19.07 4.93a10 10 0 0 1 0 14.14"/>',
  sparkles: '<path d="m12 3-1.9 5.8a2 2 0 0 1-1.3 1.3L3 12l5.8 1.9a2 2 0 0 1 1.3 1.3L12 21l1.9-5.8a2 2 0 0 1 1.3-1.3L21 12l-5.8-1.9a2 2 0 0 1-1.3-1.3z"/>',
  star: '<path d="m12 2 3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01z"/>',
  upload: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M17 8l-5-5-5 5M12 3v12"/>',
  gamepad: '<path d="M6 11h4M8 9v4M15 12h.01M18 10h.01"/><rect x="2" y="6" width="20" height="12" rx="4"/>',
};
const ic = (n, cls = '') => `<svg class="ic ${cls}" viewBox="0 0 24 24">${ICONS[n] || ''}</svg>`;
function paintIcons(root = document) { root.querySelectorAll('i[data-icon]').forEach(i => { i.outerHTML = ic(i.dataset.icon); }); }

/* ------------------------------------------------------------ helpers */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const accName = a => a.alias || a.displayName || a.username;
const ALIVE = ['Launching', 'Joining', 'In game', 'In menu', 'Disconnected', 'Queued'];
function ago(t) {
  if (!t) return 'Never';
  const s = Math.max(0, Date.now() / 1000 - t);
  if (s < 45) return 'Just now';
  if (s < 3600) return `${Math.round(s / 60)}m ago`;
  if (s < 86400) return `${Math.round(s / 3600)}h ago`;
  return `${Math.round(s / 86400)}d ago`;
}
const debounce = (fn, ms) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };
async function api(name, ...args) {
  try {
    const r = await window.pywebview.api[name](...args);
    if (r && r.locked && name !== 'lock_status') { location.reload(); }
    return r;
  }
  catch (e) { console.error(name, e); return { ok: false, error: String(e) }; }
}
function avatar(a, cls = '') {
  return a.avatar ? `<img src="${esc(a.avatar)}" class="${cls}" draggable="false">` : `<div class="ph ${cls}">${esc(accName(a)[0] || '?').toUpperCase()}</div>`;
}
const profileById = id => S.st.profiles.find(p => p.id === id);
const profileOptions = (sel, extra) => (extra || '') + S.st.profiles.map(p => `<option value="${p.id}" ${p.id === sel ? 'selected' : ''}>${esc(p.name)}</option>`).join('');
const lookOptions = (sel, extra) => extra.concat((S.st.looks || []).map(l => [l.id, l.name])).map(([v, n]) => `<option value="${v}" ${v === sel ? 'selected' : ''}>${esc(n)}</option>`).join('');
const lvlBars = n => `<span class="lvl">${[1, 2, 3, 4].map(i => `<i class="${i <= n ? 'f' : ''}"></i>`).join('')}</span>`;

/* ------------------------------------------------------------ toasts / modal / drawer */
function toast(text, kind = 'info') {
  const el = document.createElement('div');
  el.className = `toast ${kind}`;
  el.innerHTML = `<span class="k"></span><span>${esc(text)}</span>`;
  $('#toasts').append(el);
  setTimeout(() => { el.classList.add('out'); setTimeout(() => el.remove(), 400); }, 3200);
}
function modal(html) {
  const m = $('#modal');
  m.innerHTML = `<div class="box">${html}</div>`;
  m.classList.add('on');
  m.onclick = e => { if (e.target === m) closeModal(); };
}
function closeModal() { $('#modal').classList.remove('on'); }
function confirmBox(title, text, ok = 'Confirm') {
  return new Promise(res => {
    modal(`<h3>${esc(title)}</h3><p>${esc(text)}</p><div class="acts"><button class="btn" id="cNo">Cancel</button><button class="btn primary" id="cYes">${esc(ok)}</button></div>`);
    $('#cNo').onclick = () => { closeModal(); res(false); };
    $('#cYes').onclick = () => { closeModal(); res(true); };
  });
}
/* Roblox windows not started by ROcat block multi-instance and looks: offer to close them */
let foreignAsked = false;
function foreignBox(n, launching) {
  return new Promise(res => {
    const many = n === 1 ? 'A Roblox window is' : `${n} Roblox windows are`;
    modal(`<div class="fx-icon">${ic('power')}</div><h3>Roblox is already open</h3>
      <p>${many} open that ROcat didn't start. Close ${n === 1 ? 'it' : 'them'} so multi-instance and looks work properly?</p>
      <div class="acts">${launching ? `<button class="btn" id="fxCancel">Cancel</button><button class="btn" id="fxKeep">Launch anyway</button>` : `<button class="btn" id="fxKeep">Keep open</button>`}
        <button class="btn primary" id="fxClose">${ic('power')}Close ${n === 1 ? 'it' : 'them'}</button></div>`);
    const done = v => { closeModal(); res(v); };
    $('#fxClose').onclick = async () => {
      const b = $('#fxClose'); b.disabled = true; b.innerHTML = '<span class="spin"></span>';
      const r = await api('close_foreign');
      toast(r.closed ? `Closed ${r.closed} Roblox window${r.closed > 1 ? 's' : ''}` : 'Nothing to close', 'ok');
      done('closed');
    };
    $('#fxKeep').onclick = () => done('keep');
    const c = $('#fxCancel'); if (c) c.onclick = () => done('cancel');
  });
}
async function checkForeign(launching) {
  const r = await api('foreign_instances');
  if (!r || !r.count) return true;
  const v = await foreignBox(r.count, launching);
  return v !== 'cancel';
}

function scrim(on) {
  let s = $('.scrim');
  if (!s) { s = document.createElement('div'); s.className = 'scrim'; s.onclick = closeDrawer; document.body.append(s); }
  s.classList.toggle('on', on);
}

/* ------------------------------------------------------------ navigation */
const NAV = {
  alts: [['home', 'home', 'Home'], ['accounts', 'users', 'Accounts'], ['games', 'star', 'Games'], ['presets', 'layers', 'Presets'], ['servers', 'globe', 'Servers'], ['optimize', 'zap', 'Optimize'], ['settings', 'cog', 'Settings']],
  purrfect: [['play', 'play', 'Play'], ['games', 'star', 'Games'], ['looks', 'palette', 'Looks'], ['skies', 'cloudIc', 'Skies'], ['cursors', 'pointer', 'Cursors'], ['fonts', 'type', 'Fonts'], ['sounds', 'volume', 'Sounds'], ['visuals', 'sparkles', 'Visuals'], ['friends', 'users', 'Friends'], ['gallery', 'image', 'Gallery'], ['stats', 'activity', 'Stats'], ['settings', 'cog', 'Settings']],
};
const TITLES = { play: 'Play', home: 'Home', accounts: 'Accounts', presets: 'Presets', optimize: 'Optimization', settings: 'Settings',
  servers: 'Servers', games: 'Saved games', friends: 'Friends online', gallery: 'Screenshots', stats: 'Playtime',
  looks: 'Looks', skies: 'Skies', cursors: 'Cursors', fonts: 'Fonts', sounds: 'Sounds', visuals: 'Visuals' };
const RENDER = {};
S.mode = 'alts';
const lastPage = { alts: 'home', purrfect: 'play' };
const SIDE_SUB = { alts: 'Roblox alt manager', purrfect: 'Purrfect client' };
function sideTheme(side = S.mode) { return side === 'purrfect' ? (S.st.settings.themeClient || 'midnight') : S.st.settings.theme; }
function buildNav() {
  const nav = $('#nav');
  nav.innerHTML = '<div class="nav-indicator"></div>' + NAV[S.mode].map(([p, icon, label], i) =>
    `<button data-page="${p}" style="--i:${i}"><i data-icon="${icon}"></i><span>${label}</span></button>`).join('');
  nav.classList.remove('swap'); void nav.offsetWidth; nav.classList.add('swap');
  paintIcons(nav);
  $$('#nav button').forEach(b => b.onclick = () => setPage(b.dataset.page));
}
function setSide(side, quiet) {
  const apply = () => {
    S.mode = side;
    document.body.dataset.side = side;
    $('#brandSub').textContent = SIDE_SUB[side];
    applyTheme(sideTheme(side));
    buildNav();
    setPage(lastPage[side]);
  };
  if (quiet) return apply();
  api('save_settings', { side });
  S.st.settings.side = side;
  const b = $('#brand');
  b.classList.remove('flip-in'); b.classList.add('flip-out');
  setTimeout(() => { apply(); b.classList.remove('flip-out'); b.classList.add('flip-in'); }, 260);
}
function toggleSide() { setSide(S.mode === 'alts' ? 'purrfect' : 'alts'); }
function setPage(p) {
  S.page = p;
  lastPage[S.mode] = p;
  $$('#nav button').forEach(b => b.classList.toggle('active', b.dataset.page === p));
  moveIndicator();
  $('#pageTitle').textContent = TITLES[p];
  $$('.page').forEach(el => el.classList.remove('active'));
  const el = $('#page-' + p);
  void el.offsetWidth;
  el.classList.add('active');
  el.scrollTop = 0;
  render(true);
}
function moveIndicator() {
  const b = $(`#nav button[data-page="${S.page}"]`);
  const ind = $('.nav-indicator');
  if (b && ind) ind.style.transform = `translateY(${b.offsetTop}px)`;
}
function render(animate = false) {
  (RENDER[S.page] || (() => {}))(animate);
  updateSide();
}
function navBadges() {
  const bad = (S.st.accounts || []).filter(a => a.status === 'Login expired').length;
  const b = $('#nav button[data-page="accounts"]');
  if (!b) return;
  let el = $('.nav-badge', b);
  if (bad && !el) { el = document.createElement('span'); el.className = 'nav-badge'; b.append(el); }
  if (el) { if (bad) { el.textContent = bad; el.title = `${bad} login${bad > 1 ? 's' : ''} expired`; } else el.remove(); }
}
function updateSide() {
  navBadges();
  $('#sideRunning').textContent = S.st.running;
  const m = $('#sideMulti .dot');
  m.className = 'dot' + (S.st.multiActive ? ' on' : '');
}
function stag(animate) { return animate ? 'stagger' : ''; }

/* ------------------------------------------------------------ shared UI bits */
function segHTML(name, value, opts) {
  return `<div class="seg" data-seg="${name}">${opts.map(([v, l]) => `<button data-v="${v}" class="${v === value ? 'on' : ''}">${l}</button>`).join('')}<span class="knob"></span></div>`;
}
function syncSegs(root = document) {
  $$('.seg', root).forEach(seg => {
    const on = $('button.on', seg) || $('button', seg);
    const k = $('.knob', seg);
    k.style.left = on.offsetLeft + 'px';
    k.style.width = on.offsetWidth + 'px';
  });
}
function bindSeg(root, name, cb) {
  const seg = $(`.seg[data-seg="${name}"]`, root);
  if (!seg) return;
  $$('button', seg).forEach(b => b.onclick = () => {
    $$('button', seg).forEach(x => x.classList.toggle('on', x === b));
    syncSegs(seg.parentElement);
    cb(b.dataset.v);
  });
}
function rangeHTML(id, val, min, max, step = 1) {
  return `<input type="range" class="range" id="${id}" min="${min}" max="${max}" step="${step}" value="${val}">`;
}
function fillRange(el) { el.style.setProperty('--fill', ((el.value - el.min) / (el.max - el.min) * 100) + '%'); }
function switchHTML(id, on) { return `<label class="switch"><input type="checkbox" id="${id}" ${on ? 'checked' : ''}><i></i></label>`; }
function flashSaved(el) { if (!el) return; el.classList.add('show'); clearTimeout(el._t); el._t = setTimeout(() => el.classList.remove('show'), 1300); }

/* ============================================================ HOME */
function renderHome(animate) {
  const st = S.st, accs = st.accounts;
  const inGame = accs.filter(a => a.status === 'In game').length;
  const h = new Date().getHours();
  const greet = h < 5 ? 'Late night' : h < 12 ? 'Good morning' : h < 18 ? 'Good afternoon' : 'Good evening';
  const presets = st.presets.map((p, i) => {
    const pa = p.accounts.map(id => accs.find(a => a.id === id)).filter(Boolean);
    const prof = p.profile === '__account__' ? 'Own settings' : (profileById(p.profile)?.name || '—');
    return `<div class="ptile" style="--i:${i}" onclick="launchPreset('${p.id}')">
      <b>${esc(p.name)}</b><small class="muted">${pa.length} account${pa.length === 1 ? '' : 's'} · ${esc(prof)}</small>
      <div class="play">${ic('play')}</div>
      <div class="avatars">${pa.slice(0, 7).map(a => a.avatar ? `<img src="${esc(a.avatar)}">` : `<span>${esc(accName(a)[0])}</span>`).join('')}</div></div>`;
  }).join('');
  const feed = st.activity.length ? st.activity.slice(0, 25).map(e =>
    `<div class="feed-item"><span class="k ${e.kind}"></span><span>${esc(e.text)}</span><time>${ago(e.t)}</time></div>`).join('')
    : `<div class="empty" style="padding:30px">No activity yet</div>`;
  $('#page-home').innerHTML = `
  <div class="${stag(animate)}">
    <div class="card hero" style="--i:0">
      <div><h2>${greet}</h2><p>${accs.length} accounts · ${st.running} clients running</p></div>
      <div class="actions"><button class="btn" onclick="tileMenu(this)">${ic('grid')}Tile windows</button><button class="btn primary" onclick="setPage('accounts')">${ic('users')}Accounts</button></div>
    </div>
    <div class="stats" style="--i:1">
      ${[['Accounts', accs.length, 'users'], ['Running', st.running, 'activity'], ['In game', inGame, 'gamepad'], ['Presets', st.presets.length, 'layers']]
      .map(([l, n, i]) => `<div class="card stat"><div class="label">${l}</div><div class="n">${n}</div><div class="ic-wrap">${ic(i)}</div></div>`).join('')}
    </div>
    <div class="home-grid" style="--i:2">
      <div class="card pad"><div class="section-title"><span class="label">Quick launch</span><span class="line"></span><button class="btn sm" onclick="setPage('presets')">Edit</button></div>
        <div class="preset-tiles ${stag(animate)}">${presets}</div></div>
      <div class="card pad"><div class="section-title"><span class="label">Activity</span><span class="line"></span></div><div class="feed">${feed}</div></div>
    </div>
  </div>`;
}

/* ============================================================ ACCOUNTS */
function filteredAccounts() {
  const q = S.search.trim().toLowerCase();
  return S.st.accounts.filter(a => !q || [a.username, a.displayName, a.alias].some(x => (x || '').toLowerCase().includes(q)));
}
function accCard(a, i) {
  const prof = profileById(a.profile);
  const alive = ALIVE.includes(a.status);
  return `<div class="card acc ${S.sel.has(a.id) ? 'selected' : ''}" style="--i:${i}" data-id="${a.id}" onclick="toggleSel(${a.id})">
    <div class="check">${ic('check')}</div>
    <div class="top"><div class="ava">${avatar(a)}<span class="sd" data-s="${esc(a.status)}"></span></div>
      <div class="grow"><div class="nm">${esc(accName(a))}</div><div class="un">@${esc(a.username)}</div></div></div>
    <div class="meta"><span class="pill" data-s="${esc(a.status)}">${esc(a.status)}</span>${prof ? `<span class="chip accent">${ic('zap')}${esc(prof.name.replace(' optimized', ''))}</span>` : ''}</div>
    <div class="foot"><span class="when" title="Last launched">${ago(a.lastLaunched)}</span>
      <button class="btn icon sm" title="Launch" onclick="event.stopPropagation();launchOne(${a.id})">${ic('play')}</button>
      <button class="btn icon sm" title="Close" ${alive ? '' : 'disabled'} onclick="event.stopPropagation();closeAcc(${a.id})">${ic('power')}</button>
      <button class="btn icon sm" title="Manage" onclick="event.stopPropagation();openDrawer(${a.id})">${ic('dots')}</button></div>
  </div>`;
}
function renderAccounts(animate) {
  const st = S.st, list = filteredAccounts();
  const prev = $('#page-accounts').scrollTop;
  const grid = st.accounts.length ? `<div class="acc-grid ${stag(animate)}">${list.map(accCard).join('')}</div>`
    : `<div class="card empty"><div class="big">${ic('user')}</div><b>No accounts yet</b><p class="muted" style="margin:4px 0 16px">Log in with Roblox to add your first one.</p><button class="btn primary" onclick="addAccount()">${ic('plus')}Add account</button></div>`;
  $('#page-accounts').innerHTML = `
  <div class="toolbar">
    <div class="input-icon search">${ic('search')}<input class="input" id="accSearch" placeholder="Search" value="${esc(S.search)}"></div>
    <button class="btn" onclick="selectAll()">${S.sel.size && S.sel.size === list.length ? 'Clear' : 'Select all'}</button>
    <div class="grow"></div>
    <button class="btn" onclick="healthCheck(this)" title="Check every saved login">${ic('refresh')}Check logins</button>
    <button class="btn" id="tileBtn" onclick="tileMenu(this)" title="Arrange Roblox windows (Ctrl+T)">${ic('grid')}Tile${ic('chevron', 'dd')}</button>
    <button class="btn danger" onclick="closeAll()">${ic('power')}Close all</button>
    <button class="btn primary" onclick="addAccount()">${ic('plus')}Add</button>
  </div>
  <div class="card quick">
    <span class="label">Launch</span>
    <input class="input grow" id="qGame" placeholder="Game link or place ID" value="${esc(st.settings.quickGame)}">${starBtn('qGame')}
    <select class="select" id="qProfile">${profileOptions(st.settings.quickProfile, `<option value="__account__" ${st.settings.quickProfile === '__account__' ? 'selected' : ''}>Account's own</option>`)}</select>
    <span class="sel-count"><b>${S.sel.size}</b> selected</span>
    <button class="btn primary" id="qGo" ${S.sel.size ? '' : 'disabled'} onclick="launchSelected()">${ic('play')}Launch</button>
  </div>
  ${shelfHTML('acc-shelf')}
  ${grid}`;
  $('#page-accounts').scrollTop = prev;
  const pgA = $('#page-accounts'), qg = $('#qGame');
  qg.oninput = debounce(() => { S.st.settings.quickGame = qg.value.trim(); api('save_settings', { quickGame: qg.value.trim() }); }, 400);
  bindStar(pgA, () => renderAccounts());
  bindShelf(pgA, 'qGame');
  const s = $('#accSearch');
  s.oninput = debounce(() => { S.search = s.value; renderAccounts(); const n = $('#accSearch'); n.focus(); n.setSelectionRange(n.value.length, n.value.length); }, 120);
}
function patchAccounts() {
  for (const a of S.st.accounts) {
    const card = $(`.acc[data-id="${a.id}"]`);
    if (!card) continue;
    const pill = $('.pill', card);
    if (pill.dataset.s !== a.status) { pill.dataset.s = a.status; pill.textContent = a.status; $('.sd', card).dataset.s = a.status; }
    $('.when', card).textContent = ago(a.lastLaunched);
    $$('.foot .btn', card)[1].disabled = !ALIVE.includes(a.status);
  }
}
function toggleSel(id) {
  S.sel.has(id) ? S.sel.delete(id) : S.sel.add(id);
  $(`.acc[data-id="${id}"]`)?.classList.toggle('selected', S.sel.has(id));
  const c = $('.sel-count b'); if (c) c.textContent = S.sel.size;
  const g = $('#qGo'); if (g) g.disabled = !S.sel.size;
}
function selectAll() {
  const list = filteredAccounts();
  if (S.sel.size === list.length) S.sel.clear(); else list.forEach(a => S.sel.add(a.id));
  renderAccounts();
}
async function launchSelected() { await launchIds([...S.sel]); }
async function launchOne(id) { await launchIds([id]); }
async function launchIds(ids) {
  if (!await checkForeign(true)) return;
  const game = $('#qGame')?.value ?? S.st.settings.quickGame;
  const profile = $('#qProfile')?.value ?? S.st.settings.quickProfile;
  const r = await api('launch_accounts', ids, { game, profile });
  if (!r.ok) return toast(r.error, 'error');
  toast(`Launching ${ids.length} account${ids.length > 1 ? 's' : ''}`, 'info');
}
async function closeAcc(id) {
  const a = S.st.accounts.find(x => x.id === id);
  if (!await confirmBox(`Close ${a ? accName(a) : 'this account'}?`, 'Its Roblox window closes and you leave the game.', 'Close')) return;
  await api('close_accounts', [id]);
}
async function closeAll() { if (await confirmBox('Close all clients?', 'Every running Roblox window will be closed.', 'Close all')) await api('close_all'); }
async function tileWindows() {
  const r = await api('tile_windows');
  toast(r.count ? `Tiled ${r.count} window${r.count > 1 ? 's' : ''}` : 'No Roblox windows open', r.count ? 'ok' : 'warn');
}

/* ---- add account */
function addAccount() {
  modal(`<h3>Add account</h3><p>Log in once, ROcat keeps the session.</p>
    <div class="login-opts">
      <button class="login-opt" onclick="loginRoblox()"><span class="gi">${ic('globe')}</span><span><b>Log in with Roblox</b><small>Opens the real Roblox login page</small></span></button>
      <button class="login-opt" onclick="cookieForm()"><span class="gi">${ic('key')}</span><span><b>Paste cookie</b><small>.ROBLOSECURITY value</small></span></button>
      <button class="login-opt" onclick="bulkForm()"><span class="gi">${ic('layers')}</span><span><b>Add many</b><small>Paste several cookies at once</small></span></button>
    </div>`);
}
async function loginRoblox() {
  modal(`<div class="row"><div class="spin"></div><b>Waiting for login…</b></div><p style="margin:10px 0 0">Finish logging in in the Roblox window. Close it to cancel.</p>`);
  const r = await api('login_account');
  closeModal();
  if (r.ok) {
    toast(`Added ${r.username}`, 'ok'); await refresh();
    if (await confirmBox('Add another account?', 'The Roblox login opens again, fresh and logged out.', 'Add another')) loginRoblox();
  }
  else toast(r.error, r.error === 'Login cancelled' ? 'warn' : 'error');
}
function cookieForm() {
  modal(`<h3>Paste cookie</h3><p>Treat it like a password.</p>
    <textarea class="input" id="ck" rows="5" placeholder="_|WARNING:-DO-NOT-SHARE-THIS…"></textarea>
    <div class="acts"><button class="btn" onclick="addAccount()">Back</button><button class="btn primary" id="ckGo">Add</button></div>`);
  $('#ck').focus();
  $('#ckGo').onclick = async () => {
    const b = $('#ckGo'); b.disabled = true; b.innerHTML = '<span class="spin"></span>';
    const r = await api('add_cookie', $('#ck').value);
    if (r.ok) { closeModal(); toast(`Added ${r.username}`, 'ok'); await refresh(); }
    else { b.disabled = false; b.textContent = 'Add'; toast(r.error, 'error'); }
  };
}

/* ---- account drawer */
function openDrawer(id) {
  const a = S.st.accounts.find(x => x.id === id);
  if (!a) return;
  S.drawerId = id;
  const d = $('#drawer');
  d.innerHTML = `
    <button class="btn icon sm close-x" onclick="closeDrawer()">${ic('x')}</button>
    <div class="d-head"><div class="ava">${avatar(a)}<span class="sd" data-s="${esc(a.status)}"></span></div>
      <div><div style="font-size:17px;font-weight:750">${esc(a.displayName)}</div><div class="muted">@${esc(a.username)}</div>
      <div style="margin-top:6px"><span class="pill" data-s="${esc(a.status)}">${esc(a.status)}</span></div></div></div>
    <div class="field"><span class="label">Alias</span><input class="input" id="dAlias" placeholder="Optional" value="${esc(a.alias)}"></div>
    <div class="field"><span class="label">Optimization</span><select class="select" id="dProf">${profileOptions(a.profile, `<option value="" ${!a.profile ? 'selected' : ''}>None</option>`)}</select>
      <div class="hint">Used when launched outside a preset, or by presets set to "Account's own".</div></div>
    <div class="field"><span class="label">Look</span><select class="select look-select" id="dLook">${lookOptions(a.look || '', [['', 'Global look'], ['__vanilla__', 'Vanilla Roblox']])}</select></div>
    <div class="field"><span class="label">Note</span><textarea class="input" id="dNote" rows="3" style="font-family:var(--font)">${esc(a.note)}</textarea></div>
    <div class="two field"><div><span class="label">Last launched</span><div style="margin-top:6px">${ago(a.lastLaunched)}</div></div><div><span class="label">User ID</span><div style="margin-top:6px" class="muted">${a.id}</div></div></div>
    <div class="field"><span class="label">Recent sessions</span><div class="hist" id="dHist"><div class="muted" style="font-size:12px">Loading…</div></div></div>
    <div class="row" style="margin-top:22px"><button class="btn grow" id="dCheck">${ic('refresh')}Check login</button><button class="btn danger" id="dDel">${ic('trash')}Remove</button></div>`;
  loadHistory(id);
  d.classList.add('open'); scrim(true);
  const save = debounce(async () => {
    await api('update_account', id, { alias: $('#dAlias').value.trim(), profile: $('#dProf').value, look: $('#dLook').value, note: $('#dNote').value });
    await refresh(false);
  }, 350);
  $('#dAlias').oninput = save; $('#dNote').oninput = save; $('#dProf').onchange = save; $('#dLook').onchange = save;
  $('#dCheck').onclick = async () => { const r = await api('check_account', id); toast(r.valid ? 'Login is valid' : 'Login expired, add it again', r.valid ? 'ok' : 'error'); };
  $('#dDel').onclick = async () => {
    if (!await confirmBox(`Remove ${accName(a)}?`, 'Its saved login is deleted from this PC.', 'Remove')) return;
    await api('remove_account', id); S.sel.delete(id); closeDrawer(); await refresh();
  };
}
function closeDrawer() { $('#drawer').classList.remove('open'); scrim(false); S.drawerId = null; }

/* ============================================================ PRESETS */
function curPreset() {
  let p = S.st.presets.find(x => x.id === S.presetId);
  if (!p) { p = S.st.presets[0]; S.presetId = p?.id; }
  return p;
}
function renderPresets(animate) {
  const p = curPreset(), st = S.st;
  const slots = st.presets.map((x, i) => `<div class="slot ${x.id === p.id ? 'on' : ''}" style="--i:${i}" onclick="S.presetId='${x.id}';renderPresets()">
      <b>${esc(x.name)}</b><small>${x.accounts.length} acc · ${esc(x.game ? 'Game set' : 'No game')}</small></div>`).join('');
  const picks = st.accounts.map(a => `<div class="pick ${p.accounts.includes(a.id) ? 'on' : ''}" data-id="${a.id}">${avatar(a)}<span>${esc(accName(a))}</span></div>`).join('')
    || `<span class="muted">Add accounts first.</span>`;
  const ph = { public: '', job: 'Server Job ID', private: 'Private server link' }[p.server];
  $('#page-presets').innerHTML = `
  <div class="split">
    <div class="slots ${stag(animate)}">${slots}<button class="slot-add" style="--i:${st.presets.length}" onclick="newPreset()">${ic('plus')}New slot</button>
      <button class="slot-add" onclick="importItem('preset')">${ic('upload')}Import preset</button></div>
    <div class="card editor" id="pEd">
      <div class="editor-head"><input class="name-in" id="pName" value="${esc(p.name)}" spellcheck="false">
        <span class="saved" id="pSaved">${ic('check')}Saved</span>
        <button class="btn icon" title="Share preset" onclick="exportItem('preset','${p.id}')">${ic('upload')}</button>
        <button class="btn icon" title="Duplicate" onclick="dupPreset()">${ic('copy')}</button>
        <button class="btn icon danger" title="Delete" onclick="delPreset()">${ic('trash')}</button>
        <button class="btn primary" onclick="launchPreset('${p.id}')">${ic('play')}Launch</button></div>
      <div class="field"><span class="label">Game</span><input class="input" id="pGame" placeholder="Game link or place ID" value="${esc(p.game)}"><div class="hint" id="pGameName"></div></div>
      <div class="field"><span class="label">Server</span><div class="row">${segHTML('server', p.server, [['public', 'Public'], ['job', 'Server ID'], ['private', 'Private']])}
        <input class="input grow" id="pServer" placeholder="${ph}" value="${esc(p.serverValue)}" style="${p.server === 'public' ? 'visibility:hidden' : ''}"></div></div>
      <div class="two field">
        <div><span class="label">Optimization</span><div style="margin-top:7px"><select class="select" id="pProf">${profileOptions(p.profile, `<option value="__account__" ${p.profile === '__account__' ? 'selected' : ''}>Account's own</option>`)}</select></div></div>
        <div><span class="label">Delay between launches</span><div class="row" style="margin-top:7px;height:38px">${rangeHTML('pDelay', p.delay, 0, 60)}<b class="mono" id="pDelayV" style="width:40px;text-align:right">${p.delay}s</b></div></div>
      </div>
      <div class="field"><span class="label">Look</span><div style="margin-top:7px"><select class="select look-select" id="pLook">${lookOptions(p.look || '__account__', [['__account__', "Account's own"], ['__vanilla__', 'Vanilla Roblox']])}</select></div></div>
      <div class="opt" style="padding:4px 0 16px"><div class="t"><b>Auto-rejoin</b><small>${S.st.settings.autoRejoin ? 'Already on for every account in Settings' : 'Relaunch on crash or disconnect'}</small></div>${switchHTML('pRejoin', p.autoRejoin || !!S.st.settings.autoRejoin)}</div>
      ${scheduleHTML(p)}
      <div class="field"><div class="row" style="margin-bottom:8px"><span class="label">Accounts</span><span class="chip" id="pCount">${p.accounts.length}</span><div class="grow"></div>
        <button class="btn sm" id="pAll">All</button><button class="btn sm" id="pNone">None</button></div>
        <div class="pick-grid" id="pPicks">${picks}</div></div>
    </div>
  </div>`;
  syncSegs($('#pEd'));
  const ed = $('#pEd'), save = debounce(async () => { await api('save_preset', p); flashSaved($('#pSaved')); refreshSlots(); }, 300);
  $('#pName').oninput = e => { p.name = e.target.value; save(); };
  const gameName = debounce(async v => { const n = v ? await api('game_name', v) : null; const h = $('#pGameName'); if (h) h.innerHTML = typeof n === 'string' && n ? `${ic('gamepad')} ${esc(n)}` : ''; }, 500);
  $('#pGame').oninput = e => { p.game = e.target.value.trim(); save(); gameName(p.game); };
  gameName(p.game);
  bindSeg(ed, 'server', v => {
    p.server = v; save();
    const i = $('#pServer'); i.style.visibility = v === 'public' ? 'hidden' : 'visible'; i.placeholder = { job: 'Server Job ID', private: 'Private server link' }[v] || '';
  });
  $('#pServer').oninput = e => { p.serverValue = e.target.value.trim(); save(); };
  $('#pProf').onchange = e => { p.profile = e.target.value; save(); };
  $('#pLook').onchange = e => { p.look = e.target.value; save(); };
  const d = $('#pDelay'); fillRange(d); d.oninput = () => { fillRange(d); p.delay = +d.value; $('#pDelayV').textContent = d.value + 's'; save(); };
  $('#pRejoin').onchange = e => { p.autoRejoin = e.target.checked; save(); };
  if (S.st.settings.autoRejoin) { $('#pRejoin').disabled = true; $('#pRejoin').closest('.switch')?.classList.add('locked'); }
  const syncPicks = () => { $$('.pick', ed).forEach(el => el.classList.toggle('on', p.accounts.includes(+el.dataset.id))); $('#pCount').textContent = p.accounts.length; };
  $$('.pick', ed).forEach(el => el.onclick = () => {
    const id = +el.dataset.id; p.accounts = p.accounts.includes(id) ? p.accounts.filter(x => x !== id) : [...p.accounts, id]; syncPicks(); save();
  });
  bindSchedule(ed, p, save);
  $('#pAll').onclick = () => { p.accounts = st.accounts.map(a => a.id); syncPicks(); save(); };
  $('#pNone').onclick = () => { p.accounts = []; syncPicks(); save(); };
}
function refreshSlots() {
  $$('#page-presets .slot').forEach((el, i) => {
    const x = S.st.presets[i]; if (!x) return;
    $('b', el).textContent = x.name; $('small', el).textContent = `${x.accounts.length} acc · ${x.game ? 'Game set' : 'No game'}`;
  });
}
async function newPreset() { const r = await api('new_preset'); S.presetId = r.id; await refresh(false); renderPresets(); }
async function dupPreset() { const r = await api('duplicate_preset', S.presetId); S.presetId = r.id; await refresh(false); renderPresets(); toast('Duplicated', 'ok'); }
async function delPreset() {
  const p = curPreset();
  if (!await confirmBox(`Delete ${p.name}?`, 'This slot will be removed.', 'Delete')) return;
  await api('delete_preset', p.id); S.presetId = null; await refresh(false); renderPresets();
}
async function launchPreset(id) {
  if (!await checkForeign(true)) return;
  const r = await api('launch_preset', id);
  if (!r.ok) toast(r.error, 'error');
}

/* ============================================================ OPTIMIZE */
const OPT = {
  texture: [[-1, 'Auto'], [0, 'Lowest'], [1, 'Low'], [2, 'Medium'], [3, 'High']],
  msaa: [[-1, 'Auto'], [0, 'Off'], [2, '2×'], [4, '4×'], [8, '8×']],
  lod: [['auto', 'Auto'], ['low', 'Low'], ['lowest', 'Lowest']],
  grass: [[-1, 'Auto'], [0, 'Off'], [40, 'Short'], [100, 'Medium']],
  api: [['auto', 'Auto'], ['d3d11', 'DirectX 11'], ['vulkan', 'Vulkan'], ['opengl', 'OpenGL']],
  priority: [['idle', 'Idle'], ['below', 'Below normal'], ['normal', 'Normal'], ['above', 'Above normal']],
  trimSec: [[0, 'Off'], [15, 'Every 15s'], [30, 'Every 30s'], [60, 'Every 1m'], [120, 'Every 2m'], [300, 'Every 5m']],
  size: [['keep', 'Keep'], ['320x240', '320 × 240'], ['480x360', '480 × 360'], ['640x480', '640 × 480'], ['800x600', '800 × 600'], ['1280x720', '1280 × 720']],
};
function curProfile() {
  let p = S.st.profiles.find(x => x.id === S.profileId);
  if (!p) { p = S.st.profiles[0]; S.profileId = p.id; }
  return p;
}
function optSelect(path, list, val) { return `<select class="select" data-path="${path}">${list.map(([v, l]) => `<option value="${v}" ${String(v) === String(val) ? 'selected' : ''}>${l}</option>`).join('')}</select>`; }
function optRange(path, val, min, max, step, fmt) { return `${rangeHTML('r_' + path.replace('.', '_'), val, min, max, step).replace('<input', `<input data-path="${path}" data-fmt="${fmt}"`)}<span class="val">${fmtVal(fmt, val)}</span>`; }
function optSwitch(path, on) { return `<label class="switch"><input type="checkbox" data-path="${path}" ${on ? 'checked' : ''}><i></i></label>`; }
function fmtVal(fmt, v) {
  v = +v;
  return { q: v ? v : 'Auto', fps: v ? v + ' fps' : 'Off', pct: v ? v + '%' : 'Off', cores: v ? v : 'All' }[fmt] ?? v;
}
function optRow(title, sub, ctl) { return `<div class="opt"><div class="t"><b>${title}</b>${sub ? `<small>${sub}</small>` : ''}</div><div class="ctl">${ctl}</div></div>`; }
function group(icon, title, rows) { return `<div class="card opt-group"><div class="gh"><span class="gi">${ic(icon)}</span><b>${title}</b></div>${rows}</div>`; }

function renderOptimize(animate) {
  const st = S.st, p = curProfile(), g = p.graphics, pr = p.process, w = p.window;
  const slots = st.profiles.map((x, i) => `<div class="slot ${x.id === p.id ? 'on' : ''}" style="--i:${i}" onclick="S.profileId='${x.id}';renderOptimize()">
      <b>${esc(x.name)}${lvlBars(x.level || 0)}</b><small>${esc(x.desc || (x.builtin ? 'Built-in' : 'Custom'))}</small></div>`).join('');
  const builtin = st.builtinIds.includes(p.id);
  $('#page-optimize').innerHTML = `
  <div class="split">
    <div class="slots ${stag(animate)}">${slots}<button class="slot-add" style="--i:${st.profiles.length}" onclick="newProfile()">${ic('plus')}New profile</button></div>
    <div id="oEd">
      <div class="card editor" style="margin-bottom:14px;padding:16px 20px">
        <div class="editor-head" style="margin:0"><input class="name-in" id="oName" value="${esc(p.name)}" spellcheck="false">
          <span class="saved" id="oSaved">${ic('check')}Saved</span>
          <button class="btn icon" title="Duplicate" onclick="dupProfile()">${ic('copy')}</button>
          ${builtin ? `<button class="btn icon" title="Reset to default" onclick="resetProfile()">${ic('reset')}</button>`
      : `<button class="btn icon danger" title="Delete" onclick="delProfile()">${ic('trash')}</button>`}</div>
        <input class="input" id="oDesc" style="margin-top:8px;height:32px" value="${esc(p.desc || '')}" placeholder="Short description">
      </div>
      <div class="${stag(animate)}">
      ${group('image', 'Graphics', [
        optRow('Render quality', 'Forced graphics level', optRange('graphics.quality', g.quality, 0, 21, 1, 'q')),
        optRow('Textures', '', optSelect('graphics.texture', OPT.texture, g.texture)),
        optRow('Anti-aliasing', '', optSelect('graphics.msaa', OPT.msaa, g.msaa)),
        optRow('Mesh detail', 'Lower = simpler models', optSelect('graphics.lod', OPT.lod, g.lod)),
        optRow('Grass', '', optSelect('graphics.grass', OPT.grass, g.grass)),
        optRow('Remove skybox', 'Plain gray sky', optSwitch('graphics.skyGray', g.skyGray)),
        optRow('Freeze lighting', 'Stops lighting updates', optSwitch('graphics.pauseVoxelizer', g.pauseVoxelizer)),
        optRow('Ignore DPI scaling', 'Renders fewer pixels on scaled screens', optSwitch('graphics.noDpiScale', g.noDpiScale)),
        optRow('Graphics API', '', optSelect('graphics.api', OPT.api, g.api)),
      ].join(''))}
      ${group('cpu', 'Performance', [
        optRow('FPS target', 'Fast flag, may be ignored by Roblox', optRange('graphics.fpsTarget', g.fpsTarget, 0, 240, 1, 'fps')),
        optRow('CPU limit', 'Hard cap, always enforced', optRange('process.cpuLimit', pr.cpuLimit, 0, 100, 1, 'pct')),
        optRow('Priority', '', optSelect('process.priority', OPT.priority, pr.priority)),
        optRow('CPU cores', 'Alts are spread across cores', optRange('process.cores', pr.cores, 0, st.cpuCount, 1, 'cores')),
      ].join(''))}
      ${group('mem', 'Memory', optRow('Trim memory', 'Frees RAM from the client', optSelect('process.trimSec', OPT.trimSec, pr.trimSec)))}
      ${group('window', 'Window & sound', [
        optRow('Window size', '', optSelect('window.size', OPT.size, w.size)),
        optRow('Mute', '', optSwitch('window.mute', w.mute)),
      ].join(''))}
      ${group('flag', 'Fast flags', `<div style="padding:8px 18px 18px">
        <div class="label" style="margin-bottom:7px">Custom flags (JSON)</div>
        <textarea class="input" id="oCustom" rows="5" spellcheck="false" placeholder='{ "FFlagExample": "True" }'>${esc(Object.keys(p.custom).length ? JSON.stringify(p.custom, null, 2) : '')}</textarea>
        <div class="hint" id="oCustomHint">Only allowlisted flags take effect.</div>
        <details style="margin-top:10px"><summary class="label" style="cursor:pointer">Generated file</summary><pre id="oPreview" class="input" style="height:auto;padding:10px 12px;margin-top:8px;font:11.5px/1.5 var(--mono);white-space:pre-wrap;user-select:text"></pre></details>
      </div>`)}
      </div>
    </div>
  </div>`;
  const ed = $('#oEd');
  const preview = debounce(async () => { const f = await api('flags_preview', p); const el = $('#oPreview'); if (el) el.textContent = JSON.stringify(f, null, 2); }, 200);
  const save = debounce(async () => { await api('save_profile', p); flashSaved($('#oSaved')); preview(); }, 300);
  preview();
  $('#oName').oninput = e => { p.name = e.target.value; save(); };
  $('#oDesc').oninput = e => { p.desc = e.target.value; save(); };
  $$('[data-path]', ed).forEach(el => {
    const [sec, key] = el.dataset.path.split('.');
    const set = v => { p[sec][key] = v; save(); };
    if (el.type === 'checkbox') el.onchange = () => set(el.checked);
    else if (el.type === 'range') {
      fillRange(el);
      el.oninput = () => { fillRange(el); el.nextElementSibling.textContent = fmtVal(el.dataset.fmt, el.value); set(+el.value); };
    } else el.onchange = () => set(isNaN(+el.value) || el.value === '' ? el.value : +el.value);
  });
  $('#oCustom').oninput = e => {
    const t = e.target.value.trim(), hint = $('#oCustomHint');
    try {
      const v = t ? JSON.parse(t) : {};
      if (typeof v !== 'object' || Array.isArray(v)) throw 0;
      p.custom = v; e.target.style.borderColor = ''; hint.textContent = 'Only allowlisted flags take effect.'; save();
    } catch { e.target.style.borderColor = 'var(--err)'; hint.textContent = 'Invalid JSON'; }
  };
}
async function newProfile() { const r = await api('new_profile', null); S.profileId = r.id; await refresh(false); renderOptimize(); }
async function dupProfile() { const r = await api('new_profile', S.profileId); S.profileId = r.id; await refresh(false); renderOptimize(); toast('Duplicated', 'ok'); }
async function resetProfile() {
  if (!await confirmBox('Reset profile?', 'It goes back to its default settings.', 'Reset')) return;
  await api('reset_profile', S.profileId); await refresh(false); renderOptimize(); toast('Reset', 'ok');
}
async function delProfile() {
  const p = curProfile();
  if (!await confirmBox(`Delete ${p.name}?`, 'Accounts and presets using it fall back to their defaults.', 'Delete')) return;
  await api('delete_profile', p.id); S.profileId = null; await refresh(false); renderOptimize();
}

/* ============================================================ SETTINGS */
const THEMES = [
  ['midnight', 'Midnight', ['#060a14', '#101a33', '#3b82f6', '#22d3ee']],
  ['void', 'Void', ['#07050c', '#171026', '#8b5cf6', '#d946ef']],
  ['sakura', 'Sakura', ['#0d060e', '#240e22', '#ec4899', '#a855f7']],
  ['blossom', 'Blossom', ['#fff3f8', '#ffffff', '#ff6fae', '#ffa6cf']],
];
async function renderSettings(animate) {
  const st = S.st.settings;
  const curTheme = sideTheme();
  const themes = THEMES.map(([id, name, [bg, pn, a1, a2]]) => `<div class="theme-card ${curTheme === id ? 'on' : ''}" data-theme-id="${id}">
      <div class="prev" style="background:${bg}"><div class="sb" style="background:${pn}"></div><div class="mn"><i style="background:linear-gradient(90deg,${a1},${a2})"></i><i style="background:${pn}"></i><i style="background:${pn}"></i></div></div>
      <div class="nm">${name}${curTheme === id ? ic('check') : ''}</div></div>`).join('');
  $('#page-settings').innerHTML = `<div class="${stag(animate)}">
    <div class="section-title" style="--i:0"><span class="label">${S.mode === 'purrfect' ? 'Purrfect theme' : 'Alt manager theme'}</span><span class="line"></span>
      ${S.mode === 'purrfect' && st.themeClient !== st.theme ? `<button class="btn sm ghost" id="sMatch">${ic('copy')}Same as Alt manager</button>` : ''}</div>
    <div class="theme-note" style="--i:0">Each side keeps its own colours. Click the logo to switch side and pick a theme there too.</div>
    <div class="themes" style="--i:1">${themes}</div>
    <div class="card setting-list" style="margin-top:12px;--i:2">
      ${optRow('Logo', 'Auto follows the theme', `<div class="logo-pick">${['auto', 'angels', 'cuddle', 'kitten'].map(k => `<button data-logo="${k}" class="${k === 'auto' ? 'auto' : ''} ${(st.logo || 'auto') === k ? 'on' : ''}">${k === 'auto' ? 'AUTO' : `<img src="${LOGOS[k]}">`}</button>`).join('')}</div>`)}
      ${optRow('Animations', '', switchHTML('sAnim', st.animations))}</div>

    ${S.mode === 'purrfect' ? `
    <div class="section-title" style="--i:3"><span class="label">Roblox files</span><span class="line"></span></div>
    <div class="card setting-list" style="--i:4">
      ${optRow('Apply look now', 'For starting Roblox outside ROcat, lasts until Roblox updates', `<button class="btn sm primary" id="sApplyLook">${ic('check')}Apply</button>`)}
      ${optRow('Vanilla Roblox', 'Puts every original file back', `<button class="btn sm" id="sVanilla">${ic('reset')}Restore</button>`)}
    </div>` : `
    <div class="section-title" style="--i:3"><span class="label">Launching</span><span class="line"></span></div>
    <div class="card setting-list" style="--i:4">
      ${optRow('Look for alts', 'Used by accounts set to Global look', `<select class="select look-select" id="sAltLook" style="height:32px">${lookOptions(st.globalLook || '', [['', 'None (vanilla)']])}</select>`)}
      ${optRow('Multi-instance', 'Run several clients at once', switchHTML('sMulti', st.multiInstance))}
      ${optRow('Launcher', 'ROcat applies flags itself', segHTML('method', st.launchMethod, [['direct', 'ROcat'], ['protocol', 'Roblox']]))}
      ${optRow('Default delay', 'Between each account', `${rangeHTML('sDelay', st.delay, 0, 60)}<span class="val" id="sDelayV">${st.delay}s</span>`)}
      ${optRow('Replace running session', 'Relaunching closes the old client', switchHTML('sClose', st.closeExisting))}
      ${optRow('Rejoin attempts', 'Per account, for auto-rejoin', `${rangeHTML('sRejoin', st.rejoinMax, 1, 20)}<span class="val" id="sRejoinV">${st.rejoinMax}</span>`)}
      ${optRow('Status refresh', '', `${rangeHTML('sPoll', st.pollSec, 1, 10)}<span class="val" id="sPollV">${st.pollSec}s</span>`)}
    </div>`}

    <div class="section-title" style="--i:5"><span class="label">Roblox</span><span class="line"></span></div>
    <div class="card setting-list" style="--i:6">
      ${optRow('Installed version', '<span id="rbxPath">Checking…</span>', `<span class="chip" id="rbxVer">…</span><button class="btn icon sm" title="Open folder" onclick="api('open_path','roblox')">${ic('folder')}</button>`)}
      ${optRow('Custom location', 'Leave empty to detect', `<input class="input" id="sPath" style="height:32px" placeholder="Auto" value="${esc(st.robloxPath)}">`)}
    </div>

    ${settingsExtraHTML()}
    <div class="section-title" style="--i:7"><span class="label">Data</span><span class="line"></span></div>
    <div class="card setting-list" style="--i:8">
      ${optRow('Password', 'Asked every time ROcat opens', `<button class="btn sm" onclick="changePasswordBox()">${ic('key')}Change</button><button class="btn sm" onclick="lockNow()">${ic('lock')}Lock now</button>`)}
      ${optRow('Saved data', 'Logins are encrypted for your Windows user', `<button class="btn sm" onclick="api('open_path','data')">${ic('folder')}Open</button>`)}
    </div>
  </div>`;
  const pg = $('#page-settings');
  syncSegs(pg);
  const save = async patch => { const r = await api('save_settings', patch); Object.assign(S.st.settings, patch); if (r && 'multiActive' in r) S.st.multiActive = r.multiActive; updateSide(); };
  $$('.theme-card', pg).forEach(c => c.onclick = () => {
    const key = S.mode === 'purrfect' ? 'themeClient' : 'theme';
    S.st.settings[key] = c.dataset.themeId; applyTheme(c.dataset.themeId); save({ [key]: c.dataset.themeId }); renderSettings();
  });
  const match = $('#sMatch', pg);
  if (match) match.onclick = () => { S.st.settings.themeClient = st.theme; applyTheme(st.theme); save({ themeClient: st.theme }); renderSettings(); };
  $$('.logo-pick button', pg).forEach(b => b.onclick = () => {
    st.logo = b.dataset.logo; applyLogo(); save({ logo: b.dataset.logo });
    $$('.logo-pick button', pg).forEach(x => x.classList.toggle('on', x === b));
  });
  $('#sAnim').onchange = e => { document.body.classList.toggle('noanim', !e.target.checked); save({ animations: e.target.checked }); };
  bindSettingsExtra(pg, save);
  if (S.mode === 'alts') {
    $('#sMulti').onchange = e => save({ multiInstance: e.target.checked });
    $('#sClose').onchange = e => save({ closeExisting: e.target.checked });
    $('#sAltLook').onchange = e => save({ globalLook: e.target.value });
    bindSeg(pg, 'method', v => save({ launchMethod: v }));
    [['sDelay', 'delay', 's'], ['sRejoin', 'rejoinMax', ''], ['sPoll', 'pollSec', 's']].forEach(([id, key, unit]) => {
      const el = $('#' + id); fillRange(el);
      const s = debounce(v => save({ [key]: v }), 250);
      el.oninput = () => { fillRange(el); $('#' + id + 'V').textContent = el.value + unit; s(+el.value); };
    });
  } else {
    $('#sApplyLook').onclick = async () => {
      const r = await api('apply_look_now', S.st.settings.clientLook || '__vanilla__');
      if (!r.ok) return toast(r.error, 'error');
      (r.notes || []).forEach(n => toast(n, 'warn')); toast('Look applied', 'ok');
    };
    $('#sVanilla').onclick = async () => { const r = await api('apply_look_now', '__vanilla__'); toast(r.ok ? 'Roblox is back to default' : r.error, r.ok ? 'ok' : 'error'); };
  }
  $('#sPath').oninput = debounce(e => save({ robloxPath: e.target.value.trim() }), 500);
  const info = await api('roblox_info');
  if (!$('#rbxVer')) return;
  $('#rbxPath').textContent = info.path || 'Not found';
  const v = $('#rbxVer');
  v.textContent = !info.version ? 'Missing' : info.upToDate ? 'Up to date' : 'Update needed';
  v.className = 'chip ' + (info.upToDate ? 'accent' : '');
  if (!info.upToDate) v.style.color = 'var(--warn)';
}
function applyTheme(t) { document.body.dataset.theme = t; applyLogo(); }
const LOGOS = { angels: 'img/angels.jpg', cuddle: 'img/cuddle.jpg', kitten: 'img/kitten.png' };
const AUTO_LOGO = { midnight: 'angels', void: 'angels', sakura: 'kitten', blossom: 'kitten' };
function applyLogo() {
  const pick = S.st?.settings?.logo || 'auto';
  const which = pick === 'auto' ? AUTO_LOGO[document.body.dataset.theme] : pick;
  const img = $('#logoImg');
  document.body.dataset.logo = which;
  if (!img || img.dataset.which === which) return;
  if (!img.dataset.which) { img.src = LOGOS[which]; img.dataset.which = which; return; }
  img.classList.add('swap');
  setTimeout(() => { img.src = LOGOS[which]; img.dataset.which = which; img.classList.remove('swap'); }, 230);
}

/* ============================================================ live updates */
async function refresh(rerender = true) {
  S.st = await api('get_state');
  if (rerender) render();
  else updateSide();
}
window.rocat = {
  push(msg) {
    const prevIds = S.st ? S.st.accounts.map(a => a.id).join() : '';
    // presets/profiles are only edited here, so keep local copies (avoids clobbering unsaved edits)
    S.st = S.st ? { ...msg.state, presets: S.st.presets, profiles: S.st.profiles, looks: S.st.looks,
      settings: { ...msg.state.settings, ...S.st.settings, recentGames: msg.state.settings.recentGames } } : msg.state;
    if (msg.toast) toast(msg.toast.text, msg.toast.kind);
    updateSide();
    const sameAccounts = prevIds === S.st.accounts.map(a => a.id).join();
    if (S.page === 'accounts') { if (sameAccounts && msg.kind === 'status') patchAccounts(); else renderAccounts(); }
    else if (S.page === 'home') renderHome(false);
    else if (window.patchPage && window.patchPage[S.page]) window.patchPage[S.page]();
    if (S.drawerId) {
      const a = S.st.accounts.find(x => x.id === S.drawerId);
      if (a) $$('#drawer .pill, #drawer .sd').forEach(el => { el.dataset.s = a.status; if (el.classList.contains('pill')) el.textContent = a.status; });
    }
  },
};

/* ============================================================ app lock */
function lockScreen(ls) {
  return new Promise(resolve => {
    const el = document.createElement('div');
    el.id = 'lock';
    const wm = $('.brand-name')?.innerHTML || '';
    const draw = () => {
      const setup = !ls.setup;
      el.innerHTML = `
        <div class="lock-bar pywebview-drag-region"><div class="win-btns">
          <button onclick="api('win_minimize')">${ic('min')}</button><button class="close" onclick="api('win_close')">${ic('x')}</button></div></div>
        <div class="lock-card">
          <div class="lock-logo"><div class="logo"><img src="${$('#logoImg').src}"></div></div>
          <div class="lock-wm brand-name">${wm}</div>
          <h2>${setup ? 'Create a password' : 'Welcome back'}</h2>
          <p>${setup ? 'Protects ROcat and your saved logins on this PC.' : 'Enter your password to open ROcat.'}</p>
          <div class="lock-field"><input class="input" type="password" id="lkPw" placeholder="Password" autocomplete="off">
            <button class="eye" id="lkEye" tabindex="-1" title="Show">${ic('eye')}</button></div>
          ${setup ? `<div class="lock-field"><input class="input" type="password" id="lkPw2" placeholder="Repeat password" autocomplete="off"></div>
            <div class="lock-meter"><i id="lkMeter"></i></div>` : ''}
          <label class="lock-remember"><span class="switch"><input type="checkbox" id="lkRem"><i></i></span>Remember for 24 hours</label>
          <button class="btn primary lock-go" id="lkGo">${ic(setup ? 'check' : 'lock')}${setup ? 'Create password' : 'Unlock'}</button>
          <div class="lock-err" id="lkErr"></div>
          ${setup ? '' : `<button class="lock-forgot" id="lkForgot">Forgot password?</button>`}
        </div>`;
      const pw = $('#lkPw', el), pw2 = $('#lkPw2', el), err = $('#lkErr', el), card = $('.lock-card', el);
      setTimeout(() => pw.focus(), 80);
      $('#lkEye', el).onclick = () => { const t = pw.type === 'password' ? 'text' : 'password'; pw.type = t; if (pw2) pw2.type = t; };
      if (pw2) pw.oninput = () => {
        const v = pw.value, sc = (v.length >= 6) + (v.length >= 10) + /[A-Z]/.test(v) + /[0-9]/.test(v) + /[^A-Za-z0-9]/.test(v);
        const m = $('#lkMeter', el); m.style.width = Math.min(100, sc * 20) + '%'; m.dataset.s = sc < 2 ? 'weak' : sc < 4 ? 'ok' : 'strong';
      };
      const fail = msg => { err.textContent = msg; card.classList.remove('shake'); void card.offsetWidth; card.classList.add('shake'); };
      const go = async () => {
        const b = $('#lkGo', el); err.textContent = '';
        if (setup) {
          if (pw.value.length < 6) return fail('Use at least 6 characters');
          if (pw.value !== pw2.value) return fail("Passwords don't match");
        }
        b.disabled = true; const old = b.innerHTML; b.innerHTML = '<span class="spin"></span>';
        let r = setup ? await api('create_password', pw.value) : await api('unlock', pw.value, $('#lkRem', el).checked);
        if (r.ok && setup && $('#lkRem', el).checked) await api('unlock', pw.value, true);
        b.disabled = false; b.innerHTML = old;
        if (!r.ok) { pw.value = ''; if (pw2) pw2.value = ''; pw.focus(); return fail(r.error); }
        el.classList.add('out');
        setTimeout(() => { el.remove(); resolve(); }, 450);
      };
      $('#lkGo', el).onclick = go;
      el.onkeydown = e => { if (e.key === 'Enter') go(); };
      const f = $('#lkForgot', el);
      if (f) f.onclick = async () => {
        if (!await confirmBox('Reset password?', 'For your safety this removes every saved login. Your accounts stay listed and you log in to them again.', 'Reset')) return;
        await api('reset_lock'); ls.setup = false; draw(); toast('Password reset. Create a new one.', 'warn');
      };
    };
    document.body.append(el);
    draw();
  });
}
async function lockNow() {
  if (!await confirmBox('Lock ROcat?', "You'll need your password to get back in. Running Roblox windows stay open.", 'Lock')) return;
  await api('lock_now'); location.reload();
}
function changePasswordBox() {
  modal(`<h3>Change password</h3><p>You'll use it next time ROcat opens.</p>
    <div style="display:grid;gap:8px"><input class="input" type="password" id="cpOld" placeholder="Current password">
    <input class="input" type="password" id="cpNew" placeholder="New password"><input class="input" type="password" id="cpNew2" placeholder="Repeat new password"></div>
    <div class="acts"><button class="btn" onclick="closeModal()">Cancel</button><button class="btn primary" id="cpGo">Change</button></div>`);
  $('#cpOld').focus();
  $('#cpGo').onclick = async () => {
    if ($('#cpNew').value !== $('#cpNew2').value) return toast("New passwords don't match", 'error');
    const r = await api('change_password', $('#cpOld').value, $('#cpNew').value);
    if (!r.ok) return toast(r.error, 'error');
    closeModal(); toast('Password changed', 'ok');
  };
}

/* ============================================================ boot */
async function boot() {
  paintIcons();
  const ls = await api('lock_status');
  if (ls) {
    S.st = { settings: { logo: ls.logo } };
    document.body.dataset.side = ls.side;
    applyTheme(ls.theme);
    $('#brandSub').textContent = SIDE_SUB[ls.side] || SIDE_SUB.alts;
    if (ls.locked) { document.body.classList.add('locked'); await lockScreen(ls); document.body.classList.remove('locked'); }
  }
  S.st = await api('get_state');
  document.body.classList.toggle('noanim', !S.st.settings.animations);
  $('#brand').onclick = toggleSide;
  document.addEventListener('keydown', e => { if (e.key === 'Escape') { closeModal(); closeDrawer(); } });
  window.addEventListener('resize', () => { moveIndicator(); syncSegs(); });
  Object.assign(RENDER, { home: renderHome, accounts: renderAccounts, presets: renderPresets, optimize: renderOptimize, settings: renderSettings });
  if (window.initMods) await window.initMods();
  setSide(S.st.settings.side === 'purrfect' ? 'purrfect' : 'alts', true);
  setInterval(() => { if (S.page === 'accounts') patchAccounts(); }, 30000);
  setTimeout(() => checkForeign(false), 700);
  if (window.afterBoot) window.afterBoot();
}
// start once every script (app.js + mods.js) is loaded and the Python bridge is ready
let booted = false;
function tryBoot() { if (!booted && window.pywebview && window.pywebview.api && document.readyState !== 'loading') { booted = true; boot(); } }
window.addEventListener('pywebviewready', tryBoot);
/* Big screens: scale the whole interface up like browser zoom, so ROcat doesn't sit tiny in
   the corner of a 1440p/4K window. Normal sizes and mini mode stay at 1x. */
window.UIZ = 1;
function applyZoom() {
  const z = document.body.classList.contains('mini') ? 1 : Math.max(1, Math.min(1.6, innerWidth / 1440, innerHeight / 880));
  const r = Math.round(z * 20) / 20;      // steps of 5% so it doesn't jitter while resizing
  if (r === window.UIZ && document.documentElement.style.getPropertyValue('--z')) return;
  window.UIZ = r;
  document.documentElement.style.setProperty('--z', r);
  if (typeof moveIndicator === 'function') requestAnimationFrame(moveIndicator);
}
window.addEventListener('resize', applyZoom);
new MutationObserver(applyZoom).observe(document.body || document.documentElement, { attributes: true, attributeFilter: ['class'] });
document.addEventListener('DOMContentLoaded', () => { applyZoom(); new MutationObserver(applyZoom).observe(document.body, { attributes: true, attributeFilter: ['class'] }); });
document.addEventListener('DOMContentLoaded', tryBoot);
tryBoot();
