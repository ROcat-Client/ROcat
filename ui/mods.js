/* ROcat Purrfect: client side (play, looks, skies, cursors, fonts, sounds, visuals) */
'use strict';
/* big views use the sharp sky render when there is one (imported skies only have the small one) */
const skyBig = x => x?.hd || x?.img || '';
const SKY_DEFAULT_HD = 'mods/skies/_default_hd.jpg';

const M = { cat: null, filter: 'all', cmp: 'on', audio: null, color: null, variant: 'classic', acctOpen: false, slFor: 'cursor' };
const VANILLA = '__vanilla__';

window.initMods = async function () {
  M.cat = await api('mods_catalog');
  loadFonts();
  Object.assign(RENDER, { play: renderPlay, looks: renderLooks, skies: renderSkies, cursors: renderCursors, fonts: renderFonts, sounds: renderSounds, visuals: renderVisuals });
};
window.patchPage = { play: () => updateLaunch() };

/* ------------------------------------------------------------ helpers */
function items(kind) {
  const base = (M.cat[kind] || []).map(x => ({ ...x }));
  const mine = (M.cat.custom?.[kind] || []).map(x => ({ ...x, mine: true, img: x.data, file: x.data, src: x.data }));
  return base.concat(mine);
}
function item(kind, id) { return id ? items(kind).find(x => x.id === id) : null; }
function curLook() {
  const looks = S.st.looks || [];
  let l = looks.find(x => x.id === S.st.settings.clientLook);
  if (!l && looks.length) { l = looks[0]; S.st.settings.clientLook = l.id; }
  return l;
}
function selectLook(id) {
  S.st.settings.clientLook = id;
  api('save_settings', { clientLook: id });
}
function fontFamily(id) { return id ? `'rc-${id.replace(/[^a-z0-9]/gi, '')}', var(--font)` : 'var(--font)'; }
function loadFonts() {
  let css = '';
  for (const f of items('fonts')) css += `@font-face{font-family:'rc-${f.id.replace(/[^a-z0-9]/gi, '')}';src:url('${f.file}');font-display:swap}`;
  let st = $('#modFonts');
  if (!st) { st = document.createElement('style'); st.id = 'modFonts'; document.head.append(st); }
  st.textContent = css;
}
const saveLook = debounce(async l => { await api('save_look', l); flashSaved($('#lookSaved')); }, 250);
function setSlot(slot, value) { const l = curLook(); if (!l) return; l[slot] = value; saveLook(l); }
function play(src) {
  if (!src) return;
  try { M.audio?.pause(); M.audio = new Audio(src); M.audio.volume = .8; M.audio.play(); } catch (e) { }
}
function vibeFilter(list) {
  return list.filter(x => M.filter === 'all' || (M.filter === 'mine' ? x.mine : x.vibe === M.filter));
}
function filterBar(kind) {
  const hasMine = (M.cat.custom?.[kind] || []).length;
  const opts = [['all', 'All'], ['cute', 'Cute'], ['clean', 'Clean']].concat(kind === 'sounds' ? [['lofi', 'Lo-fi'], ['retro', 'Retro']] : [])
    .concat([['season', 'Seasons']]).concat(hasMine ? [['mine', 'Mine']] : []);
  return `<div class="filters">${opts.map(([v, l]) => `<button class="fchip ${M.filter === v ? 'on' : ''}" data-f="${v}">${l}</button>`).join('')}</div>`;
}
function bindFilters(root, rerender) { $$('.fchip', root).forEach(b => b.onclick = () => { M.filter = b.dataset.f; rerender(); }); }
async function importMod(kind, rerender) {
  const r = await api('import_mod', kind);
  if (!r.ok) { if (r.error !== 'cancelled') toast(r.error, 'error'); return; }
  M.cat = await api('mods_catalog'); loadFonts();
  toast(`Imported ${r.item.name}`, 'ok');
  rerender();
}

/* look strip shown at the top of editing pages */
function lookBar() {
  const l = curLook();
  return `<div class="lookbar"><span class="label">Editing</span>
    <div class="look-chips">${(S.st.looks || []).map(x => {
      const sky = item('skies', x.sky);
      return `<button class="look-chip ${x.id === l?.id ? 'on' : ''}" data-look="${x.id}"><span class="sw" style="${sky ? `background-image:url('${sky.img}')` : ''}"></span>${esc(x.name)}</button>`;
    }).join('')}</div><span class="saved" id="lookSaved">${ic('check')}Saved</span></div>`;
}
function bindLookBar(root, rerender) {
  $$('.look-chip[data-look]', root).forEach(b => b.onclick = () => { selectLook(b.dataset.look); rerender(); });
}

/* Off / On comparison */
function compare(offHTML, onHTML, label) {
  return `<div class="cmp card">
    <div class="cmp-stage"><div class="cmp-layer off ${M.cmp === 'off' ? 'show' : ''}">${offHTML}</div><div class="cmp-layer on ${M.cmp === 'on' ? 'show' : ''}">${onHTML}</div></div>
    <div class="cmp-bar"><span class="label">${label || 'Preview'}</span>${segHTML('cmp', M.cmp, [['off', 'Off'], ['on', 'On']])}</div></div>`;
}
function bindCompare(root) {
  syncSegs(root);
  bindSeg(root, 'cmp', v => { M.cmp = v; $$('.cmp-layer', root).forEach(el => el.classList.toggle('show', el.classList.contains(v))); });
}

function gallery(kind, slot, list, tile, opts = {}) {
  const sel = curLook()?.[slot] || '';
  const none = opts.noNone ? '' : `<div class="g-item none ${!sel ? 'on' : ''}" data-id="">${opts.noneTile || `<div class="g-img none-img">${ic('x')}</div>`}<div class="g-name">Roblox default</div></div>`;
  const add = opts.noImport ? '' : `<div class="g-item add" data-import="${kind}"><div class="g-img add-img">${ic('upload')}</div><div class="g-name">Import</div></div>`;
  return `<div class="gallery ${opts.cls || ''}">${none}${list.map((x, i) =>
    `<div class="g-item ${x.id === sel ? 'on' : ''}" data-id="${esc(x.id)}" style="--i:${i}" title="${esc(x.name)}">${tile(x)}${opts.noName ? '' : `<div class="g-name">${esc(x.name)}${x.mine ? `<button class="g-del" data-del="${esc(x.id)}" title="Remove">${ic('x')}</button>` : ''}</div>`}</div>`).join('')}${add}</div>`;
}
function bindGallery(root, kind, slot, rerender, onPick) {
  $$('.g-item[data-id]', root).forEach(el => el.onclick = e => {
    if (e.target.closest('.g-del')) return;
    setSlot(slot, el.dataset.id);
    $$('.g-item[data-id]', root).forEach(x => x.classList.toggle('on', x === el));
    if (onPick) onPick(el.dataset.id);
  });
  $$('.g-item[data-import]', root).forEach(el => el.onclick = () => importMod(el.dataset.import, rerender));
  $$('.g-del', root).forEach(b => b.onclick = async e => {
    e.stopPropagation();
    await api('remove_custom', kind, b.dataset.del);
    M.cat = await api('mods_catalog'); await refresh(false); rerender();
  });
}

/* ============================================================ PLAY */
function clientAccount() {
  const id = S.st.settings.clientAccount;
  return S.st.accounts.find(a => a.id === id) || S.st.accounts[0];
}
function miniLook(l, i) {
  const sky = item('skies', l.sky), cur = item('cursors', l.cursor);
  return `<button class="mini-look ${l.id === curLook()?.id ? 'on' : ''}" data-look="${l.id}" style="--i:${i}">
    <span class="ml-sky" style="${sky ? `background-image:url('${sky.img}')` : ''}"></span>
    ${cur ? `<img class="ml-cur" src="${cur.img}">` : ''}
    <span class="ml-name" style="font-family:${fontFamily(l.font)}">${esc(l.name)}</span><span class="lk-check">${ic('check')}</span></button>`;
}
function renderPlay(animate) {
  const acc = clientAccount();
  const l = curLook();
  const sky = item('skies', l?.sky);
  const recents = S.st.settings.recentGames || [];
  const accHTML = acc ? `${avatar(acc)}<div class="ap-txt"><small>Playing as</small><b>${esc(accName(acc))}</b></div>${ic('chevron')}`
    : `<div class="ap-txt"><small>No account</small><b>Add one</b></div>${ic('chevron')}`;
  $('#page-play').innerHTML = `
  <div class="play-bg" style="${sky ? `background-image:url('${skyBig(sky)}')` : ''}"></div>
  <div class="playpg ${stag(animate)}">
    <div class="play-top" style="--i:0">
      <div><div class="label">ROcat Purrfect</div><h2 class="play-title" style="font-family:${fontFamily(l?.font)}">${esc(l?.name || 'Roblox default')}</h2>
        <button class="pt-pill" id="ptPill"></button></div>
      <div class="acct-pick" id="acctPick"><button class="ap-btn" id="apBtn">${accHTML}</button>
        <div class="ap-menu ${M.acctOpen ? 'open' : ''}">${S.st.accounts.map(a => `<button class="ap-item ${a.id === acc?.id ? 'on' : ''}" data-id="${a.id}">${avatar(a)}<span>${esc(accName(a))}</span><span class="pill" data-s="${esc(a.status)}">${esc(a.status)}</span></button>`).join('')
          || `<div class="ap-empty">Log in to an account first.</div>`}
          <button class="ap-item add" id="apAdd">${ic('plus')}<span>Add account</span></button></div>
        <div class="fr-strip" id="frStrip"></div></div>
    </div>
    <div class="play-looks" style="--i:1"><div class="row" style="margin-bottom:8px"><span class="label">Look</span><div class="grow"></div><button class="btn sm ghost" onclick="setPage('looks')">${ic('edit')}Edit looks</button></div>
      <div class="ml-strip">${(S.st.looks || []).map(miniLook).join('')}</div></div>
    <div class="play-bottom" style="--i:2">
      <div class="pb-game">
        <span class="label">Game</span>
        <div class="row" style="gap:6px"><input class="input grow" id="playGame" placeholder="Game link or place ID" value="${esc(S.st.settings.clientGame || '')}">${'<button class="btn icon star-btn" data-star="playGame" title="Save this game">' + ic('star') + '</button>'}</div>
        <div class="ps-row ${S.st.settings.clientServer ? 'on' : ''}" id="psRow">
          <button class="ps-toggle" id="psToggle" title="Join a private server">${ic('key')}<span>Private server</span>${switchHTML('psOn', !!S.st.settings.clientServer)}</button>
          <input class="input ps-in" id="playServer" placeholder="Private server link" value="${esc(S.st.settings.clientServer || '')}">
        </div>
        ${shelfHTML('play-shelf')}
        <div class="recents">${recents.filter(g => !savedGames().some(x => x.place === g.place)).map(g => `<button class="recent" data-link="${esc(g.link || g.place)}">${ic('gamepad')}${esc(g.name)}</button>`).join('')}</div>
      </div>
      <div class="lb-wrap">
        <button class="launch-big" id="launchBig"><span class="lb-fill"></span><span class="lb-text">LAUNCH</span><small class="lb-sub"></small></button>
        <button class="btn sm lb-close" id="lbClose">${ic('power')}Close</button>
      </div>
    </div>
  </div>`;
  const pg = $('#page-play');
  $('#apBtn').onclick = e => { e.stopPropagation(); M.acctOpen = !M.acctOpen; $('.ap-menu', pg).classList.toggle('open', M.acctOpen); };
  document.addEventListener('click', closeAcctMenu);
  $$('.ap-item[data-id]', pg).forEach(b => b.onclick = () => {
    S.st.settings.clientAccount = +b.dataset.id; api('save_settings', { clientAccount: +b.dataset.id });
    M.acctOpen = false; renderPlay();
  });
  $('#apAdd').onclick = () => { M.acctOpen = false; addAccount(); };
  $$('.mini-look', pg).forEach(b => b.onclick = () => {
    selectLook(b.dataset.look);
    $$('.mini-look', pg).forEach(x => x.classList.toggle('on', x === b));
    const nl = curLook(), s = item('skies', nl.sky);
    const bg = $('.play-bg', pg);
    bg.classList.add('fade'); setTimeout(() => { bg.style.backgroundImage = s ? `url('${skyBig(s)}')` : ''; bg.classList.remove('fade'); }, 220);
    const t = $('.play-title', pg); t.textContent = nl.name; t.style.fontFamily = fontFamily(nl.font);
    updateLaunch();
  });
  const g = $('#playGame');
  g.oninput = debounce(() => api('save_settings', { clientGame: g.value.trim() }), 400);
  const ps = $('#playServer'), psRow = $('#psRow');
  $('#psToggle').onclick = e => { if (!e.target.closest('.switch')) $('#psOn').click(); };
  $('#psOn').onchange = e => {
    psRow.classList.toggle('on', e.target.checked);
    if (e.target.checked) setTimeout(() => ps.focus(), 250);
    else { ps.value = ''; S.st.settings.clientServer = ''; api('save_settings', { clientServer: '' }); }
  };
  ps.oninput = debounce(() => { S.st.settings.clientServer = ps.value.trim(); api('save_settings', { clientServer: ps.value.trim() }); }, 400);
  bindStar(pg, () => renderPlay());
  bindShelf(pg, 'playGame', place => { S.st.settings.clientGame = place; api('save_settings', { clientGame: place }); });
  $$('.recent', pg).forEach(b => b.onclick = () => { g.value = b.dataset.link; S.st.settings.clientGame = b.dataset.link; api('save_settings', { clientGame: b.dataset.link }); });
  $('#launchBig').onclick = async () => {
    const a = clientAccount();
    if (!a) return addAccount();
    if (ALIVE.includes(a.status)) return;
    if (!await checkForeign(true)) return;
    const server = $('#psOn').checked ? ps.value.trim() : '';
    if ($('#psOn').checked && !server) { ps.focus(); return toast('Paste the private server link', 'warn'); }
    const r = await api('client_launch', a.id, g.value.trim(), curLook()?.id || VANILLA, server);
    if (!r.ok) return toast(r.error, 'error');
    a.status = 'Queued'; updateLaunch();
  };
  $('#lbClose').onclick = async () => { const a = clientAccount(); if (a) await closeAcc(a.id); };
  updateLaunch();
  loadFriendStrip();
  loadPlaytimePill();
}
function closeAcctMenu(e) {
  if (!M.acctOpen || e.target.closest('#acctPick')) return;
  M.acctOpen = false; $('.ap-menu')?.classList.remove('open');
}
const LAUNCH_STATES = {
  Queued: ['Starting', 18, 'busy'], Launching: ['Starting', 40, 'busy'], Joining: ['Joining', 75, 'busy'],
  'In game': ['Playing', 100, 'playing'], 'In menu': ['In menu', 100, 'playing'], Disconnected: ['Disconnected', 100, 'warn'],
};
function updateLaunch() {
  const a = clientAccount(), l = curLook();
  const st = a ? LAUNCH_STATES[a.status] : null;
  $$('.launch-big').forEach(b => {
    b.dataset.state = st ? st[2] : 'idle';
    $('.lb-fill', b).style.width = (st ? st[1] : 0) + '%';
    $('.lb-text', b).textContent = st ? st[0].toUpperCase() : 'LAUNCH';
    $('.lb-sub', b).textContent = a ? `${accName(a)} · ${l ? l.name : 'Roblox default'}` : 'Add an account to play';
    const c = b.parentElement.querySelector('.lb-close');
    if (c) c.classList.toggle('show', !!(a && ALIVE.includes(a.status)));
  });
}

/* ============================================================ LOOKS */
function lookCard(l, i) {
  const sky = item('skies', l.sky), cur = item('cursors', l.cursor), font = item('fonts', l.font), death = item('sounds', l.death);
  return `<div class="lk ${l.id === curLook()?.id ? 'on' : ''}" data-look="${l.id}" style="--i:${i}">
    <div class="lk-sky" style="${sky ? `background-image:url('${sky.img}')` : ''}"></div><div class="lk-shade"></div>
    ${cur ? `<img class="lk-cur" src="${cur.img}">` : ''}
    <div class="lk-info"><div class="lk-name" style="font-family:${fontFamily(l.font)}">${esc(l.name)}</div>
      <div class="lk-icons"><span>${ic('type')}${esc(font?.name || 'Default')}</span><span>${ic('volume')}${esc(death?.name || 'Default')}</span></div></div>
    <span class="lk-check">${ic('check')}</span>
    <button class="lk-edit" data-edit="${l.id}" title="Edit">${ic('edit')}</button>
  </div>`;
}
function renderLooks(animate) {
  const looks = S.st.looks || [];
  const groups = [['Cute & clean', looks.filter(l => l.builtin && l.vibe !== 'season')], ['Seasons', looks.filter(l => l.builtin && l.vibe === 'season')], ['Yours', looks.filter(l => !l.builtin)]];
  let i = 0;
  $('#page-looks').innerHTML = `<div class="row" style="margin-bottom:4px;justify-content:flex-end;gap:8px">
      <button class="btn sm" onclick="randomLook()">${ic('dice')}Random look</button>
      <button class="btn sm" onclick="importItem('look')">${ic('upload')}Import look</button></div>` + groups.map(([name, list]) => (list.length || name === 'Yours') ? `
    <div class="section-title"><span class="label">${name}</span><span class="line"></span></div>
    <div class="lk-grid ${stag(animate)}">${list.map(l => lookCard(l, i++)).join('')}
      ${name === 'Yours' ? `<button class="lk add" id="lkNew" style="--i:${i++}">${ic('plus')}<span>New look</span></button>` : ''}</div>` : '').join('');
  const pg = $('#page-looks');
  $$('.lk[data-look]', pg).forEach(c => c.onclick = e => {
    if (e.target.closest('.lk-edit')) return;
    selectLook(c.dataset.look);
    $$('.lk[data-look]', pg).forEach(x => x.classList.toggle('on', x === c));
  });
  $$('.lk-edit', pg).forEach(b => b.onclick = e => { e.stopPropagation(); openLookEditor(b.dataset.edit); });
  $('#lkNew').onclick = async () => { const r = await api('new_look', null); await refresh(false); selectLook(r.id); renderLooks(); openLookEditor(r.id); };
}
function openLookEditor(id) {
  const l = (S.st.looks || []).find(x => x.id === id); if (!l) return;
  selectLook(id);
  const sky = item('skies', l.sky), cur = item('cursors', l.cursor), sl = item('shiftlock', l.shiftlock), font = item('fonts', l.font);
  const death = item('sounds', l.death), jump = item('sounds', l.jump), v = l.visuals || {};
  const row = (page, label, thumb, value, extra = '') => `<button class="le-row" data-go="${page}"><span class="le-thumb">${thumb}</span><span class="grow"><small>${label}</small><b>${esc(value)}</b></span>${extra}${ic('chevron', 'le-go')}</button>`;
  const d = $('#drawer');
  d.innerHTML = `
    <button class="btn icon sm close-x" onclick="closeDrawer()">${ic('x')}</button>
    <div class="le-head" style="${sky ? `background-image:url('${skyBig(sky)}')` : ''}">${cur ? `<img src="${cur.img}">` : ''}</div>
    <input class="name-in le-name" id="leName" value="${esc(l.name)}" spellcheck="false" style="font-family:${fontFamily(l.font)}">
    <div class="le-list">
      ${row('skies', 'Sky', sky ? `<img src="${sky.img}">` : ic('cloudIc'), sky?.name || 'Roblox default')}
      ${row('cursors', 'Cursor', cur ? `<img src="${cur.img}" class="fit">` : ic('pointer'), cur?.name || 'Roblox default')}
      ${row('cursors', 'Shift lock', sl ? `<img src="${sl.img}" class="fit">` : ic('plus'), sl?.name || 'Roblox default')}
      ${row('fonts', 'Font', `<span class="aa" style="font-family:${fontFamily(l.font)}">Aa</span>`, font?.name || 'Roblox default')}
      ${row('sounds', 'Death sound', ic('volume'), death?.name || 'Roblox default', death ? `<span class="snd-play mini" data-src="${death.src}">${ic('play')}</span>` : '')}
      ${row('sounds', 'Jump sound', ic('volume'), jump?.name || 'Roblox default', jump ? `<span class="snd-play mini" data-src="${jump.src}">${ic('play')}</span>` : '')}
      ${row('visuals', 'Visuals', ic('sparkles'), ({ default: 'Default', performance: 'Fast', pretty: 'Pretty', ultra: 'Ultra' })[v.quality || 'default'] + (v.graySky ? ' · gray sky' : ''))}
    </div>
    <div class="row" style="margin-top:18px"><button class="btn grow" id="leShare">${ic('upload')}Share</button><button class="btn grow" id="leDup">${ic('copy')}Duplicate</button>${l.builtin ? '' : `<button class="btn danger" id="leDel">${ic('trash')}Delete</button>`}</div>`;
  d.classList.add('open'); scrim(true);
  $('#leName').oninput = e => { l.name = e.target.value; saveLook(l); const n = $(`.lk[data-look="${l.id}"] .lk-name`); if (n) n.textContent = l.name; };
  $$('.le-row', d).forEach(b => b.onclick = e => {
    if (e.target.closest('.snd-play')) { play(e.target.closest('.snd-play').dataset.src); return; }
    closeDrawer(); setPage(b.dataset.go);
  });
  $('#leShare').onclick = () => exportItem('look', l.id);
  $('#leDup').onclick = async () => { const r = await api('new_look', l.id); await refresh(false); closeDrawer(); renderLooks(); openLookEditor(r.id); toast('Duplicated', 'ok'); };
  const del = $('#leDel');
  if (del) del.onclick = async () => {
    if (!await confirmBox(`Delete ${l.name}?`, 'This look will be removed.', 'Delete')) return;
    await api('delete_look', l.id); closeDrawer(); await refresh(false); renderLooks();
  };
}

/* ============================================================ SKIES */
function renderSkies(animate) {
  const l = curLook();
  const sky = item('skies', l?.sky);
  const gray = l?.visuals?.graySky;
  $('#page-skies').innerHTML = `${lookBar()}
  <div class="mods-split">
    ${compare(`<img src="${SKY_DEFAULT_HD}">`, `<img src="${sky ? skyBig(sky) : SKY_DEFAULT_HD}">`, sky ? esc(sky.name) : 'Roblox default')}
    <div>
      <div class="row" style="margin-bottom:10px">${filterBar('skies')}<div class="grow"></div><button class="btn sm primary" onclick="skyMaker()">${ic('wand')}Make a sky</button></div>
      ${gray ? `<div class="hint-card">${ic('cloudIc')}Gray sky is on in Visuals, so skies are hidden.</div>` : ''}
      ${gallery('skies', 'sky', vibeFilter(items('skies')), x => `<div class="g-img sky" style="background-image:url('${x.img}')"></div>`, { cls: 'sky-grid ' + stag(animate) })}
      <div class="foot-note">Shows in games that use the default sky.</div>
    </div>
  </div>`;
  const pg = $('#page-skies');
  bindLookBar(pg, renderSkies); bindFilters(pg, renderSkies); bindCompare(pg);
  bindGallery(pg, 'skies', 'sky', renderSkies, id => {
    const s = item('skies', id);
    $('.cmp-layer.on', pg).innerHTML = `<img src="${s ? skyBig(s) : SKY_DEFAULT_HD}">`;
    $('.cmp-bar .label', pg).textContent = s ? s.name : 'Roblox default';
  });
}

/* ============================================================ CURSORS */
function cursorScene(img) {
  const sky = item('skies', curLook()?.sky);
  return `<div class="cur-scene" style="background-image:url('${sky ? skyBig(sky) : SKY_DEFAULT_HD}')">${img ? `<img class="cur-big" src="${img}">` : ''}</div>`;
}
function splitId(id) {
  // "kitty-pink" -> ["kitty","pink"], "sl-kitty-pink" -> ["kitty","pink"]
  if (!id || id.startsWith('custom:')) return [null, null];
  const p = id.replace(/^sl-/, '').split('-');
  return [p.slice(0, -1).join('-'), p[p.length - 1]];
}
function shapeTiles(kind, shapes, slot) {
  const sel = curLook()?.[slot] || '';
  const [sShape] = splitId(sel);
  const pre = kind === 'shiftlock' ? 'sl-' : '';
  return shapes.map(sh => {
    const col = sh.seasonal ? M.variant : M.color;
    const id = `${pre}${sh.id}-${col}`;
    const it = item(kind, id);
    if (!it) return '';
    return `<div class="g-item cur-tile ${sShape === sh.id ? 'on' : ''}" data-slot="${slot}" data-kind="${kind}" data-shape="${sh.id}" data-seasonal="${sh.seasonal ? 1 : 0}" title="${esc(sh.name)}">
      <div class="g-img cur"><img src="${it.img}"></div><div class="g-name">${esc(sh.name)}</div></div>`;
  }).join('');
}
function renderCursors(animate) {
  const l = curLook();
  const cur = item('cursors', l?.cursor);
  const [, selColor] = splitId(l?.cursor);
  if (!M.color) M.color = (selColor && M.cat.cursorColors.some(c => c.id === selColor)) ? selColor : 'pink';
  if (['classic', 'pastel'].includes(selColor)) M.variant = selColor;
  const shapes = M.cat.cursorShapes, slShapes = M.cat.shiftShapes;
  const groups = [...new Set(shapes.map(s => s.group))];
  const slot = M.slFor === 'shiftlock' ? 'shiftlock' : 'cursor';
  const kind = slot === 'shiftlock' ? 'shiftlock' : 'cursors';
  const list = slot === 'shiftlock' ? slShapes : shapes;
  const sec = g => {
    const ss = list.filter(s => s.group === g);
    if (!ss.length) return '';
    return `<div class="section-title"><span class="label">${g}</span><span class="line"></span></div>
      <div class="gallery cur-grid ${stag(animate)}">${shapeTiles(kind, ss, slot)}</div>`;
  };
  const mine = items(kind).filter(x => x.mine);
  $('#page-cursors').innerHTML = `${lookBar()}
  <div class="mods-split">
    ${compare(cursorScene('mods/cursors/_default.png'), cursorScene(cur ? cur.img : 'mods/cursors/_default.png'), cur ? esc(cur.name) : 'Roblox default')}
    <div>
      <div class="cur-head">${segHTML('slfor', M.slFor, [['cursor', 'Cursor'], ['shiftlock', 'Shift lock']])}
        <div class="swatches">${M.cat.cursorColors.map(c => `<button class="swatch ${c.id === M.color ? 'on' : ''}" data-color="${c.id}" title="${c.name}" style="--c:${c.hex}"></button>`).join('')}</div>
        <div class="row" style="gap:8px"><span class="label">Seasons</span>${segHTML('variant', M.variant, [['classic', 'Classic'], ['pastel', 'Pastel']])}</div></div>
      <div class="gallery cur-grid" style="margin-top:12px">
        <div class="g-item none ${!l?.[slot] ? 'on' : ''}" data-none="1"><div class="g-img cur none-img">${ic('x')}</div><div class="g-name">Default</div></div>
        ${mine.map(x => `<div class="g-item cur-mine ${x.id === l?.[slot] ? 'on' : ''}" data-id="${esc(x.id)}"><div class="g-img cur"><img src="${x.img}"></div><div class="g-name">${esc(x.name)}<button class="g-del" data-del="${esc(x.id)}">${ic('x')}</button></div></div>`).join('')}
        <div class="g-item add" data-import="${kind}"><div class="g-img cur add-img">${ic('upload')}</div><div class="g-name">Upload</div></div>
      </div>
      ${groups.map(sec).join('')}
    </div>
  </div>`;
  const pg = $('#page-cursors');
  bindLookBar(pg, renderCursors); bindCompare(pg);
  bindSeg(pg, 'slfor', v => { M.slFor = v; renderCursors(); });
  bindSeg(pg, 'variant', v => { M.variant = v; recolor(); renderCursors(); });
  const showPreview = () => {
    const c = item('cursors', curLook()?.cursor);
    $('.cmp-layer.on', pg).innerHTML = cursorScene(c ? c.img : 'mods/cursors/_default.png');
    $('.cmp-bar .label', pg).textContent = c ? c.name : 'Roblox default';
  };
  // re-colour the current pick when a swatch / variant changes
  function recolor() {
    const lk = curLook(); if (!lk) return;
    for (const [sl, k, pre] of [['cursor', 'cursors', ''], ['shiftlock', 'shiftlock', 'sl-']]) {
      const [shape, col] = splitId(lk[sl]);
      if (!shape) continue;
      const seasonal = ['classic', 'pastel'].includes(col);
      const next = `${pre}${shape}-${seasonal ? M.variant : M.color}`;
      if (item(k, next)) lk[sl] = next;
    }
    saveLook(lk);
  }
  $$('.swatch', pg).forEach(b => b.onclick = () => { M.color = b.dataset.color; recolor(); renderCursors(); });
  $$('.cur-tile', pg).forEach(t => t.onclick = () => {
    const pre = t.dataset.kind === 'shiftlock' ? 'sl-' : '';
    setSlot(t.dataset.slot, `${pre}${t.dataset.shape}-${t.dataset.seasonal === '1' ? M.variant : M.color}`);
    $$('.cur-tile, .g-item.none, .cur-mine', pg).forEach(x => x.classList.toggle('on', x === t));
    showPreview();
  });
  $('.g-item[data-none]', pg).onclick = e => { setSlot(slot, ''); $$('.cur-tile, .cur-mine, .g-item[data-none]', pg).forEach(x => x.classList.toggle('on', x === e.currentTarget)); showPreview(); };
  $$('.cur-mine', pg).forEach(t => t.onclick = e => {
    if (e.target.closest('.g-del')) return;
    setSlot(slot, t.dataset.id); $$('.cur-tile, .cur-mine, .g-item[data-none]', pg).forEach(x => x.classList.toggle('on', x === t)); showPreview();
  });
  $('.g-item[data-import]', pg).onclick = () => cursorImport(kind);
  $$('.g-del', pg).forEach(b => b.onclick = async e => {
    e.stopPropagation(); await api('remove_custom', kind, b.dataset.del);
    M.cat = await api('mods_catalog'); await refresh(false); renderCursors();
  });
}

/* ============================================================ FONTS */
function fontMock(family) {
  return `<div class="font-mock" style="font-family:${family}">
    <div class="fm-top"><span>Players</span><span class="fm-pill">12</span></div>
    <div class="fm-title">Ready to play?</div>
    <div class="fm-row"><span>meow_master</span><b>1,240</b></div>
    <div class="fm-row"><span>pinkbunny</span><b>980</b></div>
    <div class="fm-btn">Respawn</div></div>`;
}
function renderFonts(animate) {
  const f = item('fonts', curLook()?.font);
  $('#page-fonts').innerHTML = `${lookBar()}
  <div class="mods-split">
    ${compare(fontMock('var(--font)'), fontMock(fontFamily(f?.id)), f ? esc(f.name) : 'Roblox default')}
    <div>
      <div class="row" style="margin-bottom:10px">${filterBar('fonts')}</div>
      ${gallery('fonts', 'font', vibeFilter(items('fonts')), x => `<div class="g-img font" style="font-family:${fontFamily(x.id)}">Aa<small>Meow!</small></div>`,
        { cls: 'font-grid ' + stag(animate), noneTile: `<div class="g-img font none-img" style="font-family:var(--font)">Aa<small>Default</small></div>` })}
      <div class="foot-note">Replaces the in-game text font. Emoji stay as they are.</div>
    </div>
  </div>`;
  const pg = $('#page-fonts');
  bindLookBar(pg, renderFonts); bindFilters(pg, renderFonts); bindCompare(pg);
  bindGallery(pg, 'fonts', 'font', renderFonts, id => {
    $('.cmp-layer.on', pg).innerHTML = fontMock(fontFamily(id));
    const x = item('fonts', id);
    $('.cmp-bar .label', pg).textContent = x ? x.name : 'Roblox default';
  });
}

/* ============================================================ SOUNDS */
function soundRows(slot) {
  const sel = curLook()?.[slot] || '';
  const list = vibeFilter(items('sounds')).filter(x => (x.uses || ['death', 'jump']).includes(slot));
  const row = (id, name, src, vibe, mine) => `<div class="snd ${id === sel ? 'on' : ''}" data-slot="${slot}" data-id="${esc(id)}">
      <button class="snd-play" data-src="${src || ''}" ${src ? '' : 'disabled'}>${ic('play')}</button>
      <span class="grow">${esc(name)}</span>${vibe ? `<span class="chip">${vibe}</span>` : ''}
      ${mine ? `<button class="g-del" data-del="${esc(id)}">${ic('x')}</button>` : ''}<span class="snd-check">${ic('check')}</span></div>`;
  return row('', 'Roblox default', '', '', false) + list.map(x => row(x.id, x.name, x.src, x.mine ? 'mine' : x.vibe, x.mine)).join('');
}
function renderSounds(animate) {
  $('#page-sounds').innerHTML = `${lookBar()}
  <div class="row" style="margin-bottom:12px">${filterBar('sounds')}<div class="grow"></div><button class="btn sm" id="sndImport">${ic('upload')}Import sound</button></div>
  <div class="two snd-cols ${stag(animate)}">
    <div class="card pad"><div class="section-title"><span class="label">Death</span><span class="line"></span></div><div class="snd-list">${soundRows('death')}</div></div>
    <div class="card pad"><div class="section-title"><span class="label">Jump</span><span class="line"></span></div><div class="snd-list">${soundRows('jump')}</div></div>
  </div>
  <div class="foot-note">Have the classic death sound? Import it as an .ogg and pick it under Death.</div>`;
  const pg = $('#page-sounds');
  bindLookBar(pg, renderSounds); bindFilters(pg, renderSounds);
  $('#sndImport').onclick = () => importMod('sounds', renderSounds);
  $$('.snd', pg).forEach(r => r.onclick = e => {
    if (e.target.closest('.snd-play') || e.target.closest('.g-del')) return;
    setSlot(r.dataset.slot, r.dataset.id);
    $$(`.snd[data-slot="${r.dataset.slot}"]`, pg).forEach(x => x.classList.toggle('on', x === r));
  });
  $$('.snd-play', pg).forEach(b => b.onclick = () => { play(b.dataset.src); b.classList.add('pulse'); setTimeout(() => b.classList.remove('pulse'), 600); });
  $$('.g-del', pg).forEach(b => b.onclick = async e => {
    e.stopPropagation(); await api('remove_custom', 'sounds', b.dataset.del);
    M.cat = await api('mods_catalog'); await refresh(false); renderSounds();
  });
}

/* ============================================================ VISUALS */
function visRow(key, title, sub, ctl, onWhen) {
  return `<div class="vis card"><div class="vis-imgs">
      <figure class="${onWhen ? '' : 'act'}"><img src="mods/visuals/${key}_off.jpg"><figcaption>Off</figcaption></figure>
      <figure class="${onWhen ? 'act' : ''}"><img src="mods/visuals/${key}_on.jpg"><figcaption>On</figcaption></figure></div>
    <div class="vis-body"><b>${title}</b><small>${sub}</small><div class="vis-ctl">${ctl}</div></div></div>`;
}
function renderVisuals(animate) {
  const l = curLook();
  const v = l?.visuals || {};
  $('#page-visuals').innerHTML = `${lookBar()}
  <div class="vis-list ${stag(animate)}">
    ${visRow('quality', 'Graphics quality', 'How pretty the world looks', segHTML('quality', v.quality || 'default', [['default', 'Default'], ['performance', 'Fast'], ['pretty', 'Pretty'], ['ultra', 'Ultra']]), v.quality === 'pretty' || v.quality === 'ultra')}
    ${visRow('msaa', 'Smooth edges', 'Included in Pretty and Ultra', `<span class="chip ${['pretty', 'ultra'].includes(v.quality) ? 'accent' : ''}">${v.quality === 'ultra' ? '8×' : v.quality === 'pretty' ? '4×' : 'Default'}</span>`, ['pretty', 'ultra'].includes(v.quality))}
    ${visRow('grass', 'Grass', '', segHTML('grass', v.grass || 'default', [['default', 'Default'], ['off', 'Off'], ['max', 'Lush']]), v.grass !== 'off')}
    ${visRow('graysky', 'Gray sky', 'Plain sky, replaces any skybox', switchHTML('vGray', !!v.graySky), !!v.graySky)}
  </div>
  <div class="card setting-list" style="margin-top:14px">
    ${optRow('Real fullscreen', 'Alt + Enter switches to true fullscreen', switchHTML('vFull', !!v.fullscreen))}
    ${optRow('Graphics API', '', `<select class="select" id="vApi" style="height:32px">${[['auto', 'Auto'], ['d3d11', 'DirectX 11'], ['vulkan', 'Vulkan'], ['opengl', 'OpenGL']].map(([a, b]) => `<option value="${a}" ${v.api === a ? 'selected' : ''}>${b}</option>`).join('')}</select>`)}
  </div>`;
  const pg = $('#page-visuals');
  bindLookBar(pg, renderVisuals); syncSegs(pg);
  const set = (k, val) => { l.visuals = { ...(l.visuals || {}), [k]: val }; saveLook(l); };
  const flip = (fig, on) => { const f = $$('figure', fig); f[0].classList.toggle('act', !on); f[1].classList.toggle('act', on); };
  bindSeg(pg, 'quality', x => { set('quality', x); renderVisuals(); });
  bindSeg(pg, 'grass', x => { set('grass', x); flip($$('.vis-imgs', pg)[2], x !== 'off'); });
  $('#vGray').onchange = e => { set('graySky', e.target.checked); flip($$('.vis-imgs', pg)[3], e.target.checked); };
  $('#vFull').onchange = e => set('fullscreen', e.target.checked);
  $('#vApi').onchange = e => set('api', e.target.value);
}


/* ============================================================ look picker
   Used by the Look fields on the Alt manager side: a card grid like the Looks tab. */
ICONS.vanilla = '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="m9 9 6 6M15 9l-6 6"/>';
ICONS.globe2 = '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>';
window.lookThumbStyle = v => {
  const l = (S.st.looks || []).find(x => x.id === v);
  const sky = l && item('skies', l.sky);
  return sky ? `background-image:url('${sky.img}')` : '';
};
window.openLookPick = (sel, done) => {
  const looks = S.st.looks || [];
  const opts = [...sel.options].map((o, i) => ({ i, v: o.value, name: o.textContent, look: looks.find(l => l.id === o.value) }));
  const extras = opts.filter(o => !o.look), mine = opts.filter(o => o.look && !o.look.builtin), built = opts.filter(o => o.look && o.look.builtin);
  const tile = o => {
    if (!o.look) return `<button class="lp-x ${o.i === sel.selectedIndex ? 'on' : ''}" data-i="${o.i}"><span class="lp-x-ic">${ic(o.v === '__account__' ? 'user' : o.v === '' && sel.id === 'dLook' ? 'globe2' : 'vanilla')}</span><b>${esc(o.name)}</b><span class="lk-check">${ic('check')}</span></button>`;
    const sky = item('skies', o.look.sky), cur = item('cursors', o.look.cursor);
    return `<button class="lk lp-card ${o.i === sel.selectedIndex ? 'on' : ''}" data-i="${o.i}">
      <div class="lk-sky" style="${sky ? `background-image:url('${sky.img}')` : ''}"></div><div class="lk-shade"></div>
      ${cur ? `<img class="lk-cur" src="${cur.img}">` : ''}
      <div class="lk-info"><div class="lk-name" style="font-family:${fontFamily(o.look.font)}">${esc(o.look.name)}</div></div>
      <span class="lk-check">${ic('check')}</span></button>`;
  };
  const sec = (t, list) => list.length ? `<div class="section-title"><span class="label">${t}</span><span class="line"></span></div><div class="lp-grid">${list.map(tile).join('')}</div>` : '';
  modal(`<h3>Pick a look</h3>
    <div class="lp">${extras.length ? `<div class="lp-xs">${extras.map(tile).join('')}</div>` : ''}${sec('Yours', mine)}${sec('ROcat looks', built)}
      ${mine.length ? '' : `<p class="muted lp-hint">Make your own in the Purrfect side's <b>Looks</b> tab and it shows up here.</p>`}</div>
    <div class="acts"><button class="btn" onclick="closeModal()">Cancel</button></div>`);
  $('#modal .box').classList.add('lp-box');
  $$('#modal [data-i]').forEach(b => b.onclick = () => { closeModal(); done(+b.dataset.i); });
};
