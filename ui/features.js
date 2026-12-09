/* ROcat: servers & follow, health, bulk add, history, layouts, schedules, friends,
   gallery, playtime, look builder, sharing, settings extras, mini mode, shortcuts */
'use strict';

Object.assign(ICONS, {
  bulb: '<path d="M9 18h6M10 22h4M12 2a7 7 0 0 0-4 12.7c.6.5 1 1.3 1 2.1V17h6v-.2c0-.8.4-1.6 1-2.1A7 7 0 0 0 12 2z"/>',
  minimize: '<rect x="3" y="3" width="18" height="18" rx="3"/><rect x="11" y="11" width="7" height="7" rx="1.5"/>',
  pin: '<path d="M12 17v5M8 3h8l-1 7 3 3H6l3-3z"/>',
  expand: '<path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  dice: '<rect x="3" y="3" width="18" height="18" rx="4"/><circle cx="8.5" cy="8.5" r="1.2"/><circle cx="15.5" cy="15.5" r="1.2"/><circle cx="15.5" cy="8.5" r="1.2"/><circle cx="8.5" cy="15.5" r="1.2"/>',
  wand: '<path d="m15 4 5 5L9 20l-5-5zM14 2v2M20 8h2M18 4l1-1"/>',
  keyboard: '<rect x="2" y="6" width="20" height="12" rx="2"/><path d="M6 10h.01M10 10h.01M14 10h.01M18 10h.01M7 14h10"/>',
  bell: '<path d="M6 8a6 6 0 1 1 12 0c0 7 3 9 3 9H3s3-2 3-9M10.3 21a1.9 1.9 0 0 0 3.4 0"/>',
  download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3"/>',
  chat: '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
  follow: '<circle cx="9" cy="7" r="4"/><path d="M3 21v-2a4 4 0 0 1 4-4h4M16 11l3 3-3 3M19 14h-6"/>',
});
const DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
const F = { srv: { tab: 'servers', game: '', list: [], sort: 'Asc', sel: new Set(), name: '' }, follow: null, friends: null, gallery: null, mini: false };
const fmtDur = s => { s = Math.round(s); const h = Math.floor(s / 3600), m = Math.round((s % 3600) / 60); return h ? `${h}h ${m}m` : `${m}m`; };

/* ============================================================ account health / bulk / history */
async function healthCheck(btn) {
  if (btn) { btn.disabled = true; setTimeout(() => btn.disabled = false, 4000); }
  await api('health_check');
  toast('Checking every login in the background', 'info');
}
function bulkForm() {
  modal(`<h3>Add many accounts</h3><p>Paste one cookie per line. Treat them like passwords.</p>
    <textarea class="input" id="bulk" rows="7" placeholder="_|WARNING:-DO-NOT-SHARE-THIS…&#10;_|WARNING:-DO-NOT-SHARE-THIS…"></textarea>
    <div class="acts"><button class="btn" onclick="addAccount()">Back</button><button class="btn primary" id="bulkGo">${ic('plus')}Add all</button></div>`);
  $('#bulk').focus();
  $('#bulkGo').onclick = async () => {
    const b = $('#bulkGo'); b.disabled = true; b.innerHTML = '<span class="spin"></span> Adding…';
    const r = await api('add_cookies', $('#bulk').value);
    closeModal();
    if (r.added?.length) toast(`Added ${r.added.length}: ${r.added.slice(0, 4).join(', ')}${r.added.length > 4 ? '…' : ''}`, 'ok');
    if (r.failed) toast(`${r.failed} couldn't be added (expired or invalid)`, 'warn');
    if (!r.added?.length && !r.failed) toast('No cookies found in that text', 'warn');
    await refresh();
  };
}
async function loadHistory(aid) {
  const h = await api('account_history', aid);
  const el = $('#dHist'); if (!el) return;
  if (!Array.isArray(h) || !h.length) { el.innerHTML = `<div class="muted" style="font-size:12px">No sessions yet.</div>`; return; }
  el.innerHTML = h.slice(0, 12).map(e => `<div class="hist-row"><span class="pill" data-s="${esc(e.status === 'Crashed' ? 'Crashed' : e.status === 'Disconnected' ? 'Disconnected' : 'Offline')}">${esc(e.status)}</span>
    <span class="grow" title="${esc(e.game || e.place)}">${esc(e.game || (e.place ? 'Place ' + e.place : 'Unknown game'))}</span><small>${fmtDur(e.end - e.start)} · ${ago(e.end)}</small></div>`).join('');
}

/* ============================================================ window layouts */
function tileMenu(btn) {
  closeMenus();
  const lays = S.st.settings.layouts || [];
  const m = document.createElement('div');
  m.className = 'menu';
  m.innerHTML = [['grid', 'Grid', 'Even tiles'], ['focus', 'Focus', 'One big, others small'], ['columns', 'Columns', 'Side by side'], ['corner', 'Corner', 'Small in a corner']]
    .map(([k, n, d]) => `<button data-l="${k}"><b>${n}</b><small>${d}</small></button>`).join('')
    + (lays.length ? '<hr>' + lays.map(l => `<button data-l="saved:${esc(l.name)}"><b>${esc(l.name)}</b><small>Saved layout</small><span class="m-del" data-del="${esc(l.name)}">${ic('x')}</span></button>`).join('') : '')
    + `<hr><button data-save="1">${ic('plus')}<b>Save current layout</b></button>`;
  document.body.append(m);
  const r = btn.getBoundingClientRect();
  m.style.left = Math.min(r.left, innerWidth - 250) + 'px'; m.style.top = (r.bottom + 6) + 'px';
  requestAnimationFrame(() => m.classList.add('open'));
  m.onclick = async e => {
    const del = e.target.closest('[data-del]');
    if (del) { e.stopPropagation(); await api('delete_layout', del.dataset.del); S.st.settings.layouts = lays.filter(l => l.name !== del.dataset.del); closeMenus(); return; }
    const b = e.target.closest('button'); if (!b) return;
    closeMenus();
    if (b.dataset.save) return saveLayoutBox();
    const res = await api('tile_layout', b.dataset.l);
    toast(res.count ? `Arranged ${res.count} window${res.count > 1 ? 's' : ''}` : 'No Roblox windows open', res.count ? 'ok' : 'warn');
  };
  setTimeout(() => document.addEventListener('click', closeMenus, { once: true }), 0);
}
function closeMenus() { $$('.menu').forEach(m => m.remove()); }
async function tileWindows() { const r = await api('tile_layout', 'grid'); toast(r.count ? `Tiled ${r.count} windows` : 'No Roblox windows open', r.count ? 'ok' : 'warn'); }
function saveLayoutBox() {
  modal(`<h3>Save layout</h3><p>Arrange your Roblox windows how you like, then save. Windows are matched in launch order.</p>
    <input class="input" id="layName" placeholder="Layout name" maxlength="24">
    <div class="acts"><button class="btn" onclick="closeModal()">Cancel</button><button class="btn primary" id="laySave">Save</button></div>`);
  $('#layName').focus();
  $('#laySave').onclick = async () => {
    const name = $('#layName').value.trim() || 'My layout';
    const r = await api('save_layout', name);
    if (!r.ok) return toast(r.error, 'error');
    closeModal(); await refresh(false); toast(`Saved "${name}" (${r.count} windows)`, 'ok');
  };
}

/* ============================================================ preset schedules */
function scheduleHTML(p) {
  const sc = p.schedule || { on: false, time: '', close: '', days: [] };
  return `<div class="field sched ${sc.on ? 'on' : ''}" id="pSched">
    <div class="opt" style="padding:4px 0 10px"><div class="t"><b>${ic('clock')} Schedule</b><small>Launch this preset automatically while ROcat runs</small></div>${switchHTML('scOn', sc.on)}</div>
    <div class="sched-body">
      <div class="days">${DAYS.map((d, i) => `<button class="day ${sc.days?.includes(i) ? 'on' : ''}" data-d="${i}">${d}</button>`).join('')}</div>
      <div class="row" style="gap:12px;margin-top:10px">
        <label class="time-in"><span>Start</span><input type="time" id="scTime" class="input" value="${esc(sc.time || '')}"></label>
        <label class="time-in"><span>Close at</span><input type="time" id="scClose" class="input" value="${esc(sc.close || '')}"></label>
        <span class="muted" style="font-size:11.5px">Leave "Close at" empty to keep them running.</span>
      </div>
    </div></div>`;
}
function bindSchedule(ed, p, save) {
  p.schedule = p.schedule || { on: false, time: '', close: '', days: [] };
  const sc = p.schedule;
  $('#scOn', ed).onchange = e => {
    sc.on = e.target.checked; $('#pSched').classList.toggle('on', sc.on);
    if (sc.on && !sc.days.length) { sc.days = [0, 1, 2, 3, 4, 5, 6]; $$('.day', ed).forEach(b => b.classList.add('on')); }
    if (sc.on && !sc.time) { sc.time = '20:00'; $('#scTime').value = '20:00'; }
    save();
  };
  $$('.day', ed).forEach(b => b.onclick = () => {
    const d = +b.dataset.d; sc.days = sc.days.includes(d) ? sc.days.filter(x => x !== d) : [...sc.days, d].sort();
    b.classList.toggle('on'); save();
  });
  $('#scTime', ed).onchange = e => { sc.time = e.target.value; save(); };
  $('#scClose', ed).onchange = e => { sc.close = e.target.value; save(); };
}

/* ============================================================ SERVERS + FOLLOW (alt manager) */
function accPicker(sel) {
  return S.st.accounts.length ? `<div class="pick-grid">${S.st.accounts.map(a => `<div class="pick ${sel.has(a.id) ? 'on' : ''}" data-id="${a.id}">${avatar(a)}<span>${esc(accName(a))}</span></div>`).join('')}</div>`
    : `<span class="muted">Add accounts first.</span>`;
}
function bindPicker(root, sel, onChange) {
  $$('.pick', root).forEach(el => el.onclick = () => {
    const id = +el.dataset.id; sel.has(id) ? sel.delete(id) : sel.add(id); el.classList.toggle('on', sel.has(id)); onChange && onChange();
  });
}
function renderServers(animate) {
  const s = F.srv;
  const tabs = segHTML('srvTab', s.tab, [['servers', 'Server browser'], ['follow', 'Follow a player']]);
  $('#page-servers').innerHTML = `
    <div class="row" style="margin-bottom:14px">${tabs}<div class="grow"></div><span class="sel-count"><b id="srvSelN">${s.sel.size}</b> accounts picked</span></div>
    <div class="card pad" style="margin-bottom:14px"><span class="label">Send these accounts</span><div style="margin-top:8px" id="srvPick">${accPicker(s.sel)}</div></div>
    <div id="srvBody" class="${stag(animate)}"></div>`;
  const pg = $('#page-servers');
  syncSegs(pg);
  bindSeg(pg, 'srvTab', v => { s.tab = v; drawSrvBody(); });
  bindPicker($('#srvPick'), s.sel, () => { $('#srvSelN').textContent = s.sel.size; });
  drawSrvBody();
}
function drawSrvBody() {
  const s = F.srv, el = $('#srvBody');
  if (!el) return;
  if (s.tab === 'follow') return drawFollow(el);
  const list = [...s.list].sort((a, b) => s.sort === 'ping' ? a.ping - b.ping : s.sort === 'Desc' ? b.playing - a.playing : a.playing - b.playing);
  el.innerHTML = `
    <div class="card quick" style="margin-bottom:12px">
      <span class="label">Game</span><input class="input grow" id="srvGame" placeholder="Game link or place ID" value="${esc(s.game || S.st.settings.quickGame || '')}">
      <button class="btn primary" id="srvFind">${ic('search')}Find servers</button></div>
    ${s.list.length ? `<div class="row" style="margin-bottom:10px"><b>${esc(s.name || 'Servers')}</b><span class="chip">${s.list.length} servers</span><div class="grow"></div>
      ${segHTML('srvSort', s.sort, [['Asc', 'Emptiest'], ['Desc', 'Fullest'], ['ping', 'Best ping']])}
      <button class="btn sm" id="srvBest">${ic('zap')}Send to ${s.sort === 'ping' ? 'best ping' : s.sort === 'Desc' ? 'fullest' : 'emptiest'}</button></div>
      <div class="srv-list">${list.slice(0, 120).map(v => `<div class="srv">
        <div class="srv-bar"><i style="width:${Math.round(v.playing / Math.max(1, v.maxPlayers) * 100)}%"></i></div>
        <b>${v.playing}/${v.maxPlayers}</b><span class="srv-ping ${v.ping < 80 ? 'good' : v.ping < 160 ? 'ok' : 'bad'}">${v.ping} ms</span><span class="muted">${v.fps} fps</span>
        <span class="srv-id" title="${esc(v.id)}">${esc(v.id.slice(0, 8))}…</span><div class="grow"></div>
        <button class="btn sm" data-job="${esc(v.id)}">${ic('play')}Send</button></div>`).join('')}</div>`
      : `<div class="card empty"><div class="big">${ic('globe')}</div><b>Find a server</b><p class="muted" style="margin-top:4px">Paste a game and pick where your accounts should go.</p></div>`}`;
  syncSegs(el);
  const find = async () => {
    const b = $('#srvFind'); b.disabled = true; b.innerHTML = '<span class="spin"></span>';
    s.game = $('#srvGame').value.trim();
    const r = await api('servers', s.game, s.sort === 'Desc' ? 'Desc' : 'Asc');
    b.disabled = false;
    if (!r.ok) { b.innerHTML = `${ic('search')}Find servers`; return toast(r.error, 'error'); }
    s.list = r.servers; s.place = r.place; s.name = r.name;
    if (!r.servers.length) toast('No open public servers right now', 'warn');
    drawSrvBody();
  };
  $('#srvFind').onclick = find;
  $('#srvGame').onkeydown = e => { if (e.key === 'Enter') find(); };
  bindSeg(el, 'srvSort', v => { s.sort = v; drawSrvBody(); });
  $$('[data-job]', el).forEach(b => b.onclick = () => sendTo(s.place, b.dataset.job));
  const best = $('#srvBest');
  if (best) best.onclick = () => { const l = [...s.list].sort((a, b) => s.sort === 'ping' ? a.ping - b.ping : s.sort === 'Desc' ? b.playing - a.playing : a.playing - b.playing); if (l[0]) sendTo(s.place, l[0].id); };
}
async function sendTo(place, job) {
  const ids = [...F.srv.sel];
  if (!ids.length) return toast('Pick the accounts to send first', 'warn');
  if (!await checkForeign(true)) return;
  const r = await api('send_to_server', ids, place, job || '');
  toast(r.ok ? `Sending ${r.count} account${r.count > 1 ? 's' : ''}` : r.error, r.ok ? 'ok' : 'error');
}
function drawFollow(el) {
  const u = F.follow;
  el.innerHTML = `
    <div class="card quick" style="margin-bottom:12px"><span class="label">Player</span>
      <input class="input grow" id="flName" placeholder="Username" value="${esc(u?.name || '')}" maxlength="20">
      <button class="btn primary" id="flFind">${ic('follow')}Find</button></div>
    ${u ? `<div class="card follow-card">
      <img class="fc-ava" src="${esc(u.avatar || '')}" onerror="this.style.visibility='hidden'">
      <div class="grow"><div style="font-size:17px;font-weight:750">${esc(u.displayName)}</div><div class="muted">@${esc(u.name)}</div>
        <div style="margin-top:6px" class="row"><span class="pill" data-s="${u.type === 2 ? 'In game' : u.type === 1 ? 'In menu' : 'Offline'}">${esc(u.status)}</span>${u.game ? `<span class="chip">${ic('gamepad')}${esc(u.game)}</span>` : ''}</div>
        <div class="hint">${u.type === 2 ? (u.jobId ? 'Their exact server is visible, your accounts will join them.' : "Their server is hidden by their privacy settings, so accounts join the same game instead.") : 'They need to be in a game to follow them.'}</div></div>
      <div class="col" style="display:grid;gap:8px"><button class="btn primary" id="flSend" ${u.type === 2 && u.placeId ? '' : 'disabled'}>${ic('play')}Send accounts</button><button class="btn sm" id="flRefresh">${ic('refresh')}Refresh</button></div>
    </div>` : `<div class="card empty"><div class="big">${ic('follow')}</div><b>Follow a player</b><p class="muted" style="margin-top:4px">Type a username to send your accounts to their server.</p></div>`}`;
  const find = async () => {
    const name = $('#flName').value.trim(); if (!name) return;
    const b = $('#flFind'); b.disabled = true; b.innerHTML = '<span class="spin"></span>';
    const r = await api('follow_lookup', name);
    b.disabled = false; b.innerHTML = `${ic('follow')}Find`;
    if (!r.ok) return toast(r.error, 'error');
    F.follow = r.user; drawFollow(el);
  };
  $('#flFind').onclick = find;
  $('#flName').onkeydown = e => { if (e.key === 'Enter') find(); };
  if (u) {
    $('#flRefresh').onclick = find;
    $('#flSend').onclick = () => sendTo(u.placeId, u.jobId);
  }
}

/* ============================================================ FRIENDS (Purrfect) */
async function loadFriends(force) {
  if (F.friends && !force && Date.now() - F.friends.t < 60000) return F.friends;
  const r = await api('friends_online', S.st.settings.clientAccount || null);
  F.friends = { t: Date.now(), ok: r.ok, error: r.error, list: r.friends || [] };
  return F.friends;
}
async function joinFriend(fid) {
  const f = F.friends?.list.find(x => x.id === fid);
  const a = S.st.accounts.find(x => x.id === S.st.settings.clientAccount) || S.st.accounts[0];
  if (!f || !a) return;
  if (!f.placeId) return toast(`${f.displayName} isn't in a game you can join`, 'warn');
  if (!await checkForeign(true)) return;
  const r = await api('send_to_server', [a.id], f.placeId, f.jobId || '', 'Purrfect');
  toast(r.ok ? `Joining ${f.displayName}${f.game ? ' in ' + f.game : ''}` : r.error, r.ok ? 'ok' : 'error');
}
function friendCard(f, i) {
  const inGame = f.type === 2;
  return `<div class="card friend" style="--i:${i}"><div class="ava">${f.avatar ? `<img src="${esc(f.avatar)}">` : `<div class="ph">${esc((f.displayName || '?')[0])}</div>`}<span class="sd" data-s="${inGame ? 'In game' : 'In menu'}"></span></div>
    <div class="grow"><b>${esc(f.displayName)}</b><small>${inGame ? esc(f.game || 'In a game') : 'Online'}</small></div>
    ${inGame && f.placeId ? `<button class="btn sm primary" onclick="joinFriend(${f.id})">${ic('play')}Join</button>` : ''}</div>`;
}
async function renderFriends(animate) {
  const pg = $('#page-friends');
  pg.innerHTML = `<div class="row" style="margin-bottom:14px"><span class="muted">Friends of the account you play on</span><div class="grow"></div><button class="btn sm" id="frRefresh">${ic('refresh')}Refresh</button></div><div id="frList"><div class="card empty"><span class="spin"></span></div></div>`;
  $('#frRefresh').onclick = () => renderFriendsList(true);
  renderFriendsList(false, animate);
}
async function renderFriendsList(force, animate) {
  const fr = await loadFriends(force);
  const el = $('#frList'); if (!el) return;
  if (!fr.ok) { el.innerHTML = `<div class="card empty"><div class="big">${ic('users')}</div><b>Couldn't load friends</b><p class="muted">${esc(fr.error || '')}</p></div>`; return; }
  el.innerHTML = fr.list.length ? `<div class="friend-grid ${stag(animate)}">${fr.list.map(friendCard).join('')}</div>`
    : `<div class="card empty"><div class="big">${ic('users')}</div><b>No friends online</b><p class="muted" style="margin-top:4px">Check back later.</p></div>`;
}
async function loadFriendStrip() {
  const el = $('#frStrip'); if (!el) return;
  const fr = await loadFriends(false);
  if (!$('#frStrip')) return;
  const inGame = (fr.list || []).filter(f => f.type === 2).slice(0, 6);
  el.innerHTML = inGame.length ? inGame.map(f => `<button class="fr-bub" title="${esc(f.displayName)}${f.game ? ' · ' + esc(f.game) : ''}" onclick="joinFriend(${f.id})">${f.avatar ? `<img src="${esc(f.avatar)}">` : esc((f.displayName || '?')[0])}<i></i></button>`).join('')
    + `<button class="fr-more" onclick="setPage('friends')">${fr.list.length} online</button>` : '';
}
async function loadPlaytimePill() {
  const el = $('#ptPill'); if (!el) return;
  const pt = await api('playtime', S.st.settings.clientAccount || null, 7);
  if (!$('#ptPill') || !pt || !pt.total) return;
  el.innerHTML = `${ic('clock')}This week ${fmtDur(pt.total)}${pt.games[0]?.name ? ` · mostly ${esc(pt.games[0].name)}` : ''}`;
  el.classList.add('show');
  el.onclick = () => setPage('stats');
}

/* ============================================================ GALLERY */
async function renderGallery(animate) {
  const pg = $('#page-gallery');
  pg.innerHTML = `<div class="row" style="margin-bottom:14px"><span class="muted" id="galInfo">Your Roblox screenshots</span><div class="grow"></div>
    <button class="btn sm" onclick="api('gallery_reveal')">${ic('folder')}Open folder</button><button class="btn sm" id="galRefresh">${ic('refresh')}Refresh</button></div>
    <div id="galGrid"><div class="card empty"><span class="spin"></span></div></div>`;
  $('#galRefresh').onclick = () => renderGallery();
  const r = await api('gallery_list');
  const el = $('#galGrid'); if (!el) return;
  if (!r.ok || !r.items.length) {
    el.innerHTML = `<div class="card empty"><div class="big">${ic('image')}</div><b>No screenshots yet</b><p class="muted" style="margin-top:4px">Press Print Screen in Roblox (or use the in-game camera) and they show up here.</p></div>`;
    return;
  }
  $('#galInfo').textContent = `${r.items.length} screenshot${r.items.length > 1 ? 's' : ''}`;
  el.innerHTML = `<div class="gal ${stag(animate)}">${r.items.map((it, k) => `<button class="gal-item" style="--i:${Math.min(k, 20)}" data-i="${it.i}"><img src="${it.thumb}" loading="lazy"><span>${ago(it.t)}</span></button>`).join('')}</div>`;
  $$('.gal-item', el).forEach(b => b.onclick = () => openShot(+b.dataset.i));
}
async function openShot(i) {
  modal(`<div class="shot"><div class="shot-img"><span class="spin"></span></div><div class="acts"><span class="muted grow" id="shotName"></span>
    <button class="btn sm" onclick="api('gallery_reveal', ${i})">${ic('folder')}Show in folder</button><button class="btn sm primary" onclick="closeModal()">Close</button></div></div>`);
  $('#modal .box').classList.add('wide');
  const r = await api('gallery_image', i);
  if (!r.ok) return closeModal();
  $('.shot-img').innerHTML = `<img src="${r.src}">`;
  $('#shotName').textContent = r.name;
}

/* ============================================================ STATS (playtime) */
async function renderStats(animate) {
  const a = S.st.accounts.find(x => x.id === S.st.settings.clientAccount) || S.st.accounts[0];
  const pg = $('#page-stats');
  pg.innerHTML = `<div class="card empty"><span class="spin"></span></div>`;
  const pt = await api('playtime', a ? a.id : null, 7);
  const hist = a ? await api('account_history', a.id) : [];
  if (!$('#page-stats')) return;
  const max = Math.max(1, ...pt.days.map(d => d.seconds));
  const dayName = iso => new Date(iso + 'T12:00').toLocaleDateString(undefined, { weekday: 'short' });
  pg.innerHTML = `<div class="${stag(animate)}">
    <div class="stats" style="margin-top:0;--i:0">
      <div class="card stat"><div class="label">This week</div><div class="n">${fmtDur(pt.total)}</div><div class="ic-wrap">${ic('clock')}</div></div>
      <div class="card stat"><div class="label">Daily average</div><div class="n">${fmtDur(pt.total / 7)}</div><div class="ic-wrap">${ic('activity')}</div></div>
      <div class="card stat"><div class="label">Games played</div><div class="n">${pt.games.length}</div><div class="ic-wrap">${ic('gamepad')}</div></div>
      <div class="card stat"><div class="label">Playing as</div><div class="n" style="font-size:18px;margin-top:10px">${a ? esc(accName(a)) : '—'}</div><div class="ic-wrap">${ic('user')}</div></div>
    </div>
    <div class="home-grid" style="--i:1">
      <div class="card pad"><div class="section-title"><span class="label">Last 7 days</span><span class="line"></span></div>
        <div class="chart">${pt.days.map(d => `<div class="bar-col" title="${fmtDur(d.seconds)}"><div class="bar" style="--h:${Math.round(d.seconds / max * 100)}%"><span>${d.seconds ? fmtDur(d.seconds) : ''}</span></div><small>${dayName(d.day)}</small></div>`).join('')}</div></div>
      <div class="card pad"><div class="section-title"><span class="label">Top games</span><span class="line"></span></div>
        ${pt.games.length ? pt.games.map(g => `<div class="tg"><span class="grow">${esc(g.name || 'Place ' + g.place)}</span><b>${fmtDur(g.seconds)}</b><div class="tg-bar"><i style="width:${Math.round(g.seconds / Math.max(1, pt.games[0].seconds) * 100)}%"></i></div></div>`).join('')
          : '<div class="muted">Play something and it shows up here.</div>'}</div>
    </div>
    <div class="card pad" style="margin-top:14px;--i:2"><div class="section-title"><span class="label">Recent sessions</span><span class="line"></span></div>
      <div class="hist">${(Array.isArray(hist) && hist.length) ? hist.slice(0, 15).map(e => `<div class="hist-row"><span class="pill" data-s="${esc(e.status === 'Crashed' ? 'Crashed' : 'Offline')}">${esc(e.status)}</span><span class="grow">${esc(e.game || (e.place ? 'Place ' + e.place : 'Unknown'))}</span><small>${fmtDur(e.end - e.start)} · ${ago(e.end)}</small></div>`).join('') : '<div class="muted">No sessions yet.</div>'}</div></div>
  </div>`;
}

/* ============================================================ look builder & sharing */
async function randomLook() {
  const r = await api('random_look');
  await refresh(false);
  S.st.settings.clientLook = r.id; api('save_settings', { clientLook: r.id });
  RENDER[S.page](); toast('Rolled a random look', 'ok');
}
async function exportItem(what, id) {
  const r = await api('export_item', what, id || '');
  if (r.ok) toast('Saved. Share it with anyone who has ROcat', 'ok');
  else if (r.error !== 'cancelled') toast(r.error, 'error');
}
async function importItem(what) {
  const r = await api('import_item', what);
  if (!r.ok) { if (r.error !== 'cancelled') toast(r.error, 'error'); return; }
  M.cat = await api('mods_catalog'); loadFonts();
  await refresh(false);
  if (what === 'look') { S.st.settings.clientLook = r.id; api('save_settings', { clientLook: r.id }); toast(`Imported look "${r.name}"`, 'ok'); }
  else if (what === 'preset') { S.presetId = r.id; toast(`Imported preset "${r.name}"`, 'ok'); }
  else toast(`Backup restored: ${r.presets} presets, ${r.accounts} accounts to log in again`, 'ok');
  render();
}
function skyMaker() {
  const st = { top: '#2b2160', mid: '#d872c8', horizon: '#ffb38a', stars: .6, clouds: .3, glow: .5, name: 'My sky' };
  modal(`<h3>${ic('wand')} Make a sky</h3><p>Pick colours from top to horizon.</p>
    <div class="sky-prev"><img id="skPrev"><span class="spin" id="skSpin"></span></div>
    <div class="sky-cols">${[['top', 'Top'], ['mid', 'Middle'], ['horizon', 'Horizon']].map(([k, l]) => `<label><span>${l}</span><input type="color" id="sk_${k}" value="${st[k]}"></label>`).join('')}</div>
    ${[['stars', 'Stars'], ['clouds', 'Clouds'], ['glow', 'Glow']].map(([k, l]) => `<div class="opt" style="padding:6px 0"><div class="t"><b>${l}</b></div><div class="ctl">${rangeHTML('sk_' + k, Math.round(st[k] * 100), 0, 100)}</div></div>`).join('')}
    <input class="input" id="skName" value="My sky" maxlength="24" style="margin-top:8px">
    <div class="acts"><button class="btn" onclick="closeModal()">Cancel</button><button class="btn primary" id="skMake">${ic('check')}Create sky</button></div>`);
  const prev = debounce(async () => {
    $('#skSpin').style.opacity = 1;
    const r = await api('make_sky', st.top, st.mid, st.horizon, st.stars, st.clouds, st.glow, true);
    if (r.ok && $('#skPrev')) { $('#skPrev').src = r.preview; $('#skSpin').style.opacity = 0; }
  }, 250);
  ['top', 'mid', 'horizon'].forEach(k => $('#sk_' + k).oninput = e => { st[k] = e.target.value; prev(); });
  ['stars', 'clouds', 'glow'].forEach(k => { const el = $('#sk_' + k); fillRange(el); el.oninput = () => { fillRange(el); st[k] = el.value / 100; prev(); }; });
  $('#skMake').onclick = async () => {
    const b = $('#skMake'); b.disabled = true; b.innerHTML = '<span class="spin"></span> Painting…';
    const r = await api('make_sky', st.top, st.mid, st.horizon, st.stars, st.clouds, st.glow, false, $('#skName').value.trim() || 'My sky');
    if (!r.ok) { b.disabled = false; b.textContent = 'Create sky'; return toast(r.error, 'error'); }
    closeModal(); M.cat = await api('mods_catalog');
    setSlot('sky', r.item.id); renderSkies(); toast(`Created "${r.item.name}"`, 'ok');
  };
  prev();
}
function cursorImport(kind) {
  modal(`<h3>Upload a cursor</h3><p>PNG with a transparent background works best.</p>
    <div class="tip-pick">
      <button class="login-opt on" data-tip="center"><span class="gi">${ic('plus')}</span><span><b>Centered</b><small>Dots, paws, faces: the middle is where you click</small></span></button>
      <button class="login-opt" data-tip="topleft"><span class="gi">${ic('pointer')}</span><span><b>Arrow</b><small>The top-left tip is where you click</small></span></button>
    </div>
    <div class="safe-note">${ic('check')}<span>Every upload is checked and rebuilt from its pixels, so it can only ever be a picture. Anything hidden inside is removed, also when you share it.</span></div>
    <div class="acts"><button class="btn" onclick="closeModal()">Cancel</button><button class="btn primary" id="cuGo">${ic('upload')}Choose image</button></div>`);
  let tip = 'center';
  $$('[data-tip]').forEach(b => b.onclick = () => { tip = b.dataset.tip; $$('[data-tip]').forEach(x => x.classList.toggle('on', x === b)); });
  $('#cuGo').onclick = async () => {
    closeModal();
    const r = await api('import_mod', kind, tip);
    if (!r.ok) { if (r.error !== 'cancelled') toast(r.error, 'error'); return; }
    M.cat = await api('mods_catalog');
    setSlot(kind === 'shiftlock' ? 'shiftlock' : 'cursor', r.item.id);
    toast(`Added "${r.item.name}"`, 'ok'); renderCursors();
  };
}

/* ============================================================ settings extras */
function settingsExtraHTML() {
  const st = S.st.settings;
  const purr = S.mode === 'purrfect';
  return `
    ${purr ? `<div class="section-title" style="--i:6"><span class="label">Purrfect</span><span class="line"></span></div>
    <div class="card setting-list" style="--i:6">
      ${optRow('Seasonal looks', 'Spooky in October, Springtime around Easter, Cozy Christmas in December', switchHTML('xSeason', !!st.autoSeasons))}
      ${optRow(`${ic('chat')} Discord status`, 'Shows "ROcat - playing [game]" on your Discord profile', switchHTML('xDiscord', !!st.discord))}
      <div class="opt discord-id ${st.discord ? '' : 'hide'}"><div class="t"><b>Discord Application ID</b><small>Make a free app named <b>ROcat</b> at discord.com/developers/applications and paste its ID</small></div>
        <div class="ctl"><input class="input" id="xDiscordId" style="height:32px" placeholder="123456789012345678" value="${esc(st.discordAppId || '')}"><button class="btn sm" id="xDiscordTest">Test</button></div></div>
    </div>` : ''}
    <div class="section-title" style="--i:6"><span class="label">App</span><span class="line"></span></div>
    <div class="card setting-list" style="--i:6">
      ${optRow(`${ic('refresh')} Auto-rejoin on disconnect`, 'Relaunches any account that disconnects or crashes. Never when you close it yourself', switchHTML('xRejoin', !!st.autoRejoin))}
      ${optRow(`${ic('bell')} Notifications`, 'Crashes, disconnects and rejoins', switchHTML('xNotify', st.notify !== false))}
      ${optRow('Keep running in the tray', 'Closing the window keeps schedules, rejoin and notifications going', switchHTML('xTray', st.closeToTray !== false))}
      ${optRow('Mini mode stays on top', 'Keeps the mini window above other windows', switchHTML('xOnTop', st.miniOnTop !== false))}
      ${optRow(`${ic('download')} Auto-update`, 'Checks your GitHub releases when ROcat starts', switchHTML('xUpd', !!st.autoUpdate))}
      <div class="opt"><div class="t"><b>Update source</b><small>GitHub owner/repo where you publish ROcat-Setup.exe</small></div>
        <div class="ctl"><input class="input" id="xRepo" style="height:32px" placeholder="yourname/rocat" value="${esc(st.updateRepo || '')}"><button class="btn sm" id="xCheck">Check</button></div></div>
      ${optRow('Backup', 'Presets, looks, settings and your account list. Never logins or your password', `<button class="btn sm" onclick="exportItem('backup')">${ic('download')}Export</button><button class="btn sm" onclick="importItem('backup')">${ic('upload')}Restore</button>`)}
      ${optRow(`${ic('bulb')} Tutorial`, 'A quick tour of this side', `<button class="btn sm" onclick="startTour()">Show me around</button>`)}
    </div>
    <div class="section-title" style="--i:6"><span class="label">Keyboard shortcuts</span><span class="line"></span></div>
    <div class="card pad keys" style="--i:6">${SHORTCUTS.map(([k, d]) => `<div class="key-row"><span>${d}</span><span>${k.split('+').map(x => `<kbd>${x}</kbd>`).join('+')}</span></div>`).join('')}</div>`;
}
function bindSettingsExtra(pg, save) {
  const on = (id, key, after) => { const el = $('#' + id, pg); if (el) el.onchange = e => { save({ [key]: e.target.checked }); after && after(e.target.checked); }; };
  on('xSeason', 'autoSeasons', async v => { if (v) { const r = await api('auto_season'); if (r.message) { toast(r.message, 'ok'); await refresh(false); } } });
  on('xDiscord', 'discord', v => $('.discord-id', pg)?.classList.toggle('hide', !v));
  on('xRejoin', 'autoRejoin', v => toast(v ? 'Accounts now rejoin when they disconnect or crash' : 'Auto-rejoin is off (presets with their own Auto-rejoin still rejoin)', 'info'));
  on('xNotify', 'notify'); on('xTray', 'closeToTray', () => syncCloseTitle()); on('xOnTop', 'miniOnTop'); on('xUpd', 'autoUpdate');
  const did = $('#xDiscordId', pg); if (did) did.oninput = debounce(() => save({ discordAppId: did.value.trim() }), 400);
  const dt = $('#xDiscordTest', pg); if (dt) dt.onclick = async () => { const r = await api('discord_test'); toast(r.ok ? 'Check your Discord profile for 15 seconds' : r.error, r.ok ? 'ok' : 'error'); };
  const repo = $('#xRepo', pg); repo.oninput = debounce(() => save({ updateRepo: repo.value.trim() }), 500);
  $('#xCheck', pg).onclick = () => checkUpdate(true);
}
async function checkUpdate(manual) {
  const r = await api('check_update');
  if (!r.ok) { if (manual) toast(r.error, 'error'); return; }
  if (!r.update) { if (manual) toast(`You're on the latest version (${r.current})`, 'ok'); return; }
  modal(`<div class="fx-icon" style="color:var(--a1);background:color-mix(in srgb,var(--a1) 15%,transparent)">${ic('download')}</div><h3>ROcat ${esc(r.update.version)} is out</h3>
    <p>You have ${esc(r.current)}. The download is checked against its checksum before it installs.</p>
    ${r.update.notes ? `<div class="notes">${esc(r.update.notes)}</div>` : ''}
    <div class="acts"><button class="btn" onclick="closeModal()">Later</button><button class="btn primary" id="upGo">${ic('download')}Update now</button></div>`);
  $('#upGo').onclick = async () => {
    const b = $('#upGo'); b.disabled = true; b.innerHTML = '<span class="spin"></span> Downloading…';
    const x = await api('install_update');
    if (!x.ok) { b.disabled = false; b.textContent = 'Update now'; toast(x.error, 'error'); }
    else toast('Installing the update, ROcat restarts in a moment', 'ok');
  };
}

/* ============================================================ mini mode */
async function toggleMini(force) {
  F.mini = force ?? !F.mini;
  document.body.classList.toggle('mini', F.mini);
  await api('win_mini', F.mini, S.st.settings.miniOnTop !== false);
  F.pinned = F.mini && S.st.settings.miniOnTop !== false;
  if (F.mini) renderMini();
}
function renderMini() {
  const el = $('#mini'); if (!el || !F.mini) return;
  const running = S.st.accounts.filter(a => ALIVE.includes(a.status));
  const purr = S.mode === 'purrfect';
  const a = S.st.accounts.find(x => x.id === S.st.settings.clientAccount) || S.st.accounts[0];
  const l = (S.st.looks || []).find(x => x.id === S.st.settings.clientLook);
  el.innerHTML = `
    <div class="mini-top pywebview-drag-region"><div class="logo"><img src="${$('#logoImg').src}"></div><b>ROcat</b><span class="chip">${S.st.running} running</span><div class="grow"></div>
      <button class="tb-btn ${F.pinned ? 'on' : ''}" id="mnPin" title="Keep on top (Ctrl+P)">${ic('pin')}</button>
      <button class="tb-btn" id="mnExit" title="Back to full size (Ctrl+M)">${ic('expand')}</button>
      <button class="tb-btn quit-btn" onclick="quitApp()" title="Quit ROcat completely (Ctrl+Q)">${ic('power')}</button></div>
    ${purr ? `<div class="mini-launch"><div class="muted" style="font-size:11px">${a ? esc(accName(a)) : 'No account'} · ${esc(l?.name || 'Roblox default')}</div>
      <button class="launch-big" id="mnLaunch"><span class="lb-fill"></span><span class="lb-text">LAUNCH</span><small class="lb-sub"></small></button><button class="btn sm lb-close" id="mnClose">${ic('power')}Close</button></div>`
      : `<div class="mini-presets">${S.st.presets.slice(0, 6).map(p => `<button class="mini-p" onclick="launchPreset('${p.id}')">${ic('play')}<span>${esc(p.name)}</span><small>${p.accounts.length}</small></button>`).join('')}</div>
      <div class="row" style="gap:6px"><button class="btn sm grow" onclick="tileMenu(this)">${ic('grid')}Tile</button><button class="btn sm grow danger" onclick="closeAll()">${ic('power')}Close all</button></div>`}
    <div class="mini-list">${running.length ? running.map(x => `<div class="mini-acc">${avatar(x)}<span class="grow">${esc(accName(x))}</span><span class="pill" data-s="${esc(x.status)}">${esc(x.status)}</span><button class="btn icon sm" onclick="closeAcc(${x.id})">${ic('power')}</button></div>`).join('') : '<div class="muted" style="text-align:center;padding:18px 0">Nothing running</div>'}</div>`;
  $('#mnExit').onclick = () => toggleMini(false);
  $('#mnPin').onclick = async () => { F.pinned = !F.pinned; await api('win_on_top', F.pinned); $('#mnPin').classList.toggle('on', F.pinned); };
  const ml = $('#mnLaunch');
  if (ml) {
    ml.onclick = async () => {
      const acc = S.st.accounts.find(x => x.id === S.st.settings.clientAccount) || S.st.accounts[0];
      if (!acc || ALIVE.includes(acc.status)) return;
      if (!await checkForeign(true)) return;
      const r = await api('client_launch', acc.id, S.st.settings.clientGame || '', S.st.settings.clientLook || '__vanilla__', S.st.settings.clientServer || '');
      if (!r.ok) toast(r.error, 'error');
    };
    $('#mnClose').onclick = async () => { const acc = S.st.accounts.find(x => x.id === S.st.settings.clientAccount); if (acc) await api('close_accounts', [acc.id]); };
    updateLaunch();
  }
}

/* ============================================================ quit */
async function quitApp() {
  const n = S.st.accounts.filter(a => ALIVE.includes(a.status)).length;
  if (n && !await confirmBox('Quit ROcat?', `Your ${n} Roblox window${n > 1 ? 's' : ''} stay open, but auto-rejoin, schedules and notifications stop until you start ROcat again.`, 'Quit')) return;
  document.body.classList.add('quitting');
  setTimeout(() => api('quit_app'), 180);
}
function syncCloseTitle() {
  const b = $('#closeBtn');
  if (b) b.title = S.st.settings.closeToTray !== false ? 'Close (ROcat keeps running in the tray)' : 'Close';
}

/* ============================================================ keyboard shortcuts */
const SHORTCUTS = [
  ['Ctrl+L', 'Launch'], ['Ctrl+T', 'Tile Roblox windows'], ['Ctrl+K', 'Search accounts'], ['Ctrl+1…9', 'Go to page'],
  ['Ctrl+Tab', 'Switch side'], ['Ctrl+M', 'Mini mode'], ['Ctrl+Q', 'Quit ROcat'], ['Ctrl+P', 'Keep mini on top'], ['Ctrl+Shift+L', 'Lock ROcat'], ['F1', 'Tutorial'], ['Esc', 'Close popups'],
];
document.addEventListener('keydown', e => {
  if ($('#lock') || $('.tour-ov')) return;
  const typing = /INPUT|TEXTAREA|SELECT/.test(document.activeElement?.tagName || '');
  const k = e.key.toLowerCase();
  if (e.key === 'F1') { e.preventDefault(); startTour(); return; }
  if (!e.ctrlKey) return;
  if (k === 'l' && e.shiftKey) { e.preventDefault(); lockNow(); return; }
  if (k === 'tab') { e.preventDefault(); toggleSide(); return; }
  if (k === 'm') { e.preventDefault(); toggleMini(); return; }
  if (k === 'q') { e.preventDefault(); quitApp(); return; }
  if (k === 'p' && F.mini) { e.preventDefault(); $('#mnPin')?.click(); return; }
  if (k === 't') { e.preventDefault(); tileWindows(); return; }
  if (k === 'k') { e.preventDefault(); if (S.mode !== 'alts') toggleSide(); setTimeout(() => { if (S.page !== 'accounts') setPage('accounts'); setTimeout(() => $('#accSearch')?.focus(), 60); }, S.mode !== 'alts' ? 320 : 0); return; }
  if (/^[1-9]$/.test(e.key) && !typing) { const n = NAV[S.mode][+e.key - 1]; if (n) { e.preventDefault(); setPage(n[0]); } return; }
  if (k === 'l') {
    e.preventDefault();
    if (F.mini) return $('#mnLaunch')?.click();
    if (S.page === 'play') return $('#launchBig')?.click();
    if (S.page === 'presets') return launchPreset(S.presetId);
    if (S.page === 'accounts' && S.sel.size) return launchSelected();
    if (S.mode === 'purrfect') { setPage('play'); setTimeout(() => $('#launchBig')?.click(), 400); }
  }
});

/* ============================================================ hooks into the rest of the app */
Object.assign(RENDER, { servers: renderServers, friends: renderFriends, gallery: renderGallery, stats: renderStats });
(function wrapPush() {
  const orig = window.rocat.push;
  window.rocat.push = msg => { orig(msg); if (F.mini) renderMini(); };
})();
window.afterBoot = async function () {
  $('#tourBtn').onclick = () => startTour();
  $('#miniBtn').onclick = () => toggleMini(true);
  $('#quitBtn').onclick = () => quitApp();
  syncCloseTitle();
  const r = await api('auto_season');
  if (r && r.message) { toast(r.message, 'ok'); await refresh(false); if (S.page === 'play') renderPlay(); }
  api('health_check');
  if ((S.st.settings.savedGames || []).length) api('refresh_saved_games');
  if (S.st.settings.autoUpdate && S.st.settings.updateRepo) setTimeout(() => checkUpdate(false), 4000);
  if (!S.st.settings.tourDone) setTimeout(() => offerTour(), 900);
};
