/* ROcat: saved games with icons, quick join from both sides */
'use strict';

Object.assign(ICONS, {
  star: '<path d="m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>',
  bookmark: '<path d="M6 3h12v18l-6-4-6 4z"/>',
});
const G = { sel: null };
const savedGames = () => S.st.settings.savedGames || [];
const fmtPlaying = n => n >= 1e6 ? (n / 1e6).toFixed(1) + 'M' : n >= 1e3 ? (n / 1e3).toFixed(n >= 1e4 ? 0 : 1) + 'k' : String(n);
const gameIcon = g => g.icon ? `<img src="${esc(g.icon)}" loading="lazy" onerror="this.replaceWith(Object.assign(document.createElement('span'),{className:'gi-ph',textContent:'${esc((g.name || '?')[0])}'}))">`
  : `<span class="gi-ph">${esc((g.name || '?')[0])}</span>`;
function placeOf(text) {
  text = (text || '').trim();
  const m = text.match(/\/games\/(\d+)/) || text.match(/[?&]placeId=(\d+)/) || text.match(/^(\d{3,15})$/);
  return m ? m[1] : '';
}
const isSaved = text => { const p = placeOf(text); return !!p && savedGames().some(g => g.place === p); };

async function saveGame(text, btn) {
  if (!placeOf(text)) return toast('Paste a game link or place ID first', 'warn');
  if (btn) { btn.disabled = true; btn.dataset.html = btn.innerHTML; btn.innerHTML = '<span class="spin"></span>'; }
  const r = await api('save_game', text);
  if (btn) { btn.disabled = false; btn.innerHTML = btn.dataset.html; }
  if (!r.ok) return toast(r.error, r.error.includes('already') ? 'info' : 'error');
  S.st.settings.savedGames = [r.game, ...savedGames()];
  toast(`Saved ${r.game.name}`, 'ok');
  return r.game;
}
async function unsaveGame(place) {
  const g = savedGames().find(x => x.place === place);
  await api('unsave_game', place);
  S.st.settings.savedGames = savedGames().filter(x => x.place !== place);
  toast(`Removed ${g ? g.name : 'game'}`, 'info');
}

/* the ★ button next to a game box: saves the game in that box, or removes it */
function starBtn(inputId) {
  const v = $('#' + inputId)?.value ?? '';
  return `<button class="btn icon star-btn ${isSaved(v) ? 'on' : ''}" data-star="${inputId}" title="Save this game">${ic('star')}</button>`;
}
function bindStar(root, onChange) {
  $$('[data-star]', root).forEach(b => {
    const inp = $('#' + b.dataset.star);
    const sync = () => b.classList.toggle('on', isSaved(inp.value));
    inp.addEventListener('input', sync);
    b.onclick = async () => {
      const p = placeOf(inp.value);
      if (isSaved(inp.value)) await unsaveGame(p); else await saveGame(inp.value, b);
      sync(); onChange && onChange();
    };
  });
}

/* a row of saved games under a game box; clicking one fills the box */
function shelfHTML(cls = '') {
  const list = savedGames();
  if (!list.length) return '';
  return `<div class="shelf ${cls}">${list.slice(0, 14).map(g => `<button class="shelf-g" data-place="${esc(g.place)}" title="${esc(g.name)}">${gameIcon(g)}<span>${esc(g.name)}</span></button>`).join('')}
    ${list.length > 14 ? `<button class="shelf-more" onclick="setPage('games')">+${list.length - 14}</button>` : ''}</div>`;
}
function bindShelf(root, inputId, after) {
  $$('.shelf-g', root).forEach(b => b.onclick = () => {
    const inp = $('#' + inputId); if (!inp) return;
    inp.value = b.dataset.place; inp.dispatchEvent(new Event('input')); inp.dispatchEvent(new Event('change'));
    $$('.shelf-g', root).forEach(x => x.classList.toggle('on', x === b));
    after && after(b.dataset.place);
  });
}

/* ------------------------------------------------------------ games page (both sides) */
function renderGames(animate) {
  const purr = S.mode === 'purrfect';
  if (!G.sel) G.sel = new Set(S.sel);
  const list = savedGames();
  const st = S.st.settings;
  $('#page-games').innerHTML = `
    <div class="card quick" style="margin-bottom:14px">
      <span class="label">Add game</span>
      <input class="input grow" id="gmAdd" placeholder="Paste a game link or place ID">
      <button class="btn primary" id="gmSave">${ic('star')}Save</button>
    </div>
    ${purr ? '' : `<div class="card pad" style="margin-bottom:14px"><div class="row"><span class="label">Join with</span><div class="grow"></div>
        <select class="select" id="gmProfile" style="height:30px">${profileOptions(st.quickProfile, `<option value="__account__" ${st.quickProfile === '__account__' ? 'selected' : ''}>Account's own</option>`)}</select>
        <span class="sel-count"><b id="gmSelN">${G.sel.size}</b> picked</span></div>
      <div style="margin-top:8px" id="gmPick">${accPicker(G.sel)}</div></div>`}
    ${list.length ? `<div class="games-grid ${stag(animate)}">${list.map((g, i) => `
      <div class="game-card" style="--i:${Math.min(i, 16)}" data-place="${esc(g.place)}">
        <div class="gc-img">${gameIcon(g)}<button class="gc-play" title="Join">${ic('play')}</button></div>
        <div class="gc-body"><b title="${esc(g.name)}">${esc(g.name)}</b>
          <small>${g.creator ? 'by ' + esc(g.creator) : 'Place ' + esc(g.place)}</small>
          ${g.playing ? `<span class="gc-live"><i></i>${fmtPlaying(g.playing)} playing</span>` : ''}</div>
        <div class="gc-acts"><button class="btn icon sm" data-act="copy" title="Copy link">${ic('copy')}</button><button class="btn icon sm" data-act="del" title="Remove">${ic('x')}</button></div>
      </div>`).join('')}</div>`
      : `<div class="card empty"><div class="big">${ic('star')}</div><b>No saved games yet</b>
         <p class="muted" style="margin-top:4px">Paste a game above, or press ★ next to any game box to keep it here for one-click joining.</p></div>`}`;
  const pg = $('#page-games');
  const add = async () => { const g = await saveGame($('#gmAdd').value, $('#gmSave')); if (g) renderGames(); };
  $('#gmSave').onclick = add;
  $('#gmAdd').onkeydown = e => { if (e.key === 'Enter') add(); };
  if (!purr) {
    bindPicker($('#gmPick'), G.sel, () => { $('#gmSelN').textContent = G.sel.size; });
    $('#gmProfile').onchange = e => api('save_settings', { quickProfile: e.target.value });
  }
  $$('.game-card', pg).forEach(c => {
    const place = c.dataset.place;
    $('.gc-play', c).onclick = () => joinSaved(place);
    $('.gc-img', c).ondblclick = () => joinSaved(place);
    $('[data-act=del]', c).onclick = async () => { await unsaveGame(place); renderGames(); };
    $('[data-act=copy]', c).onclick = () => { navigator.clipboard?.writeText(`https://www.roblox.com/games/${place}`); toast('Link copied', 'ok'); };
  });
}

async function joinSaved(place) {
  const g = savedGames().find(x => x.place === place);
  if (S.mode === 'purrfect') {
    const a = S.st.accounts.find(x => x.id === S.st.settings.clientAccount) || S.st.accounts[0];
    if (!a) return toast('Add an account first', 'warn');
    if (ALIVE.includes(a.status)) return toast(`${accName(a)} is already playing`, 'warn');
    if (!await checkForeign(true)) return;
    S.st.settings.clientGame = place; api('save_settings', { clientGame: place });
    const r = await api('client_launch', a.id, place, S.st.settings.clientLook || '__vanilla__', '');
    toast(r.ok ? `Joining ${g ? g.name : 'game'}` : r.error, r.ok ? 'ok' : 'error');
    return;
  }
  const ids = [...(G.sel || [])];
  if (!ids.length) return toast('Pick which accounts should join', 'warn');
  if (!await checkForeign(true)) return;
  const profile = $('#gmProfile')?.value ?? S.st.settings.quickProfile;
  const r = await api('launch_accounts', ids, { game: place, profile });
  toast(r.ok ? `Sending ${ids.length} account${ids.length > 1 ? 's' : ''} to ${g ? g.name : 'the game'}` : r.error, r.ok ? 'ok' : 'error');
}

RENDER.games = renderGames;
