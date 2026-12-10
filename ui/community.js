/* ROcat community: the official Discord invite (sidebar pill, home card, settings row, one friendly invite) */
'use strict';

ICONS.chat = '<path d="M21 11.5a8.4 8.4 0 0 1-9 8.4 9.3 9.3 0 0 1-3.6-.7L3 21l1.6-4.6A8 8 0 0 1 3 11.5 8.4 8.4 0 0 1 12 3a8.4 8.4 0 0 1 9 8.5z"/><path d="M12 15.2s-3.2-1.9-3.2-4a1.7 1.7 0 0 1 3.2-.9 1.7 1.7 0 0 1 3.2.9c0 2.1-3.2 4-3.2 4z"/>';
ICONS.ticket = '<path d="M3 8a2 2 0 0 0 2-2h14a2 2 0 0 0 2 2v2a2 2 0 0 0 0 4v2a2 2 0 0 0-2 2H5a2 2 0 0 0-2-2v-2a2 2 0 0 0 0-4z"/><path d="M13 6v2M13 11v2M13 16v2"/>';
ICONS.bell = '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9M10.3 21a1.9 1.9 0 0 0 3.4 0"/>';
ICONS.bulbOn = '<path d="M9 18h6M10 22h4M12 2a7 7 0 0 0-4 12.7c.6.5 1 1.3 1 2.1V17h6v-.2c0-.8.4-1.6 1-2.1A7 7 0 0 0 12 2z"/>';
ICONS.arrowR = '<path d="M5 12h14M13 6l6 6-6 6"/>';

const CM = { info: null, loading: null };
const CM_PERKS = [
  ['ticket', 'Help in minutes', 'private tickets with staff'],
  ['bell', 'First to know', 'every update & what changed'],
  ['sparkles', 'Show your looks', 'skies, cursors & setups'],
  ['bulbOn', 'Shape ROcat', 'suggest & vote on features'],
];
const cmJoined = () => (S.st.settings.community || 0) >= 2;
const cmFloat = () => ['♡', '✧', '⋆', '₊˚', '✦', '♡', '✧', '⋆']
  .map((c, i) => `<span style="--x:${(i * 13 + 6) % 96}%;--d:${(i % 4) * 0.9}s;--s:${0.8 + (i % 3) * 0.25}">${c}</span>`).join('');

async function cmLoadInfo() {
  if (CM.info) return CM.info;
  if (!CM.loading) CM.loading = api('discord_invite_info').then(r => (CM.info = r && r.ok ? r : { members: 0, online: 0 }));
  return CM.loading;
}
function cmCountsHTML(info) {
  if (!info) return `<span class="cm-count"><span class="cm-dot on"></span>loading…</span>`;
  if (info.members >= 25) {
    return `<span class="cm-count"><span class="cm-dot on"></span><b>${info.online.toLocaleString()}</b> online</span>
            <span class="cm-count"><span class="cm-dot"></span><b>${info.members.toLocaleString()}</b> members</span>`;
  }
  return `<span class="cm-count"><span class="cm-dot on"></span>a cozy new server · be one of the first ✧</span>`;
}

/* ---------------------------------------------------------------- the invite */
function communityModal(source) {
  modal(`<div class="cm">
    <div class="cm-banner"><div class="cm-float">${cmFloat()}</div></div>
    <div class="cm-icon"><img src="img/app-icon.png" draggable="false"><span class="cm-badge">${ic('chat')}</span></div>
    <div class="cm-kicker">you're invited to join</div>
    <h3 class="cm-title">ROcat Client</h3>
    <div class="cm-counts" id="cmCounts">${cmCountsHTML(CM.info)}</div>
    <div class="cm-perks">${CM_PERKS.map(([i, t, d], n) => `<div class="cm-perk" style="--i:${n}"><span class="cm-pi">${ic(i)}</span><div><b>${t}</b><small>${d}</small></div></div>`).join('')}</div>
    <button class="btn primary cm-join" id="cmJoin">${ic('chat')}Join ROcat Client${ic('arrowR', 'cm-arrow')}</button>
    <button class="cm-later" id="cmLater">${source === 'nudge' ? 'Maybe later' : 'Not now'}</button>
    <div class="cm-foot">free · staff never ask for your password or cookie ♡</div>
  </div>`);
  $('#modal .box').classList.add('cm-box');
  $('#cmJoin').onclick = () => joinCommunity();
  $('#cmLater').onclick = () => closeModal();
  cmLoadInfo().then(info => { const c = $('#cmCounts'); if (c) c.innerHTML = cmCountsHTML(info); });
}
async function joinCommunity() {
  const b = $('#cmJoin'); if (b) { b.disabled = true; b.innerHTML = '<span class="spin"></span>Opening Discord…'; }
  const r = await api('open_discord');
  if (r && r.ok) {
    S.st.settings.community = 2;
    setTimeout(() => { closeModal(); toast('See you in the server ♡', 'ok'); cmRefresh(); }, 700);
  } else {
    if (b) { b.disabled = false; b.innerHTML = `${ic('chat')}Try again`; }
    toast('Couldn\'t open Discord. Join at discord.gg/k4GQG5kcjP', 'err');
  }
}

/* ---------------------------------------------------------------- sidebar pill */
function cmPill() {
  let p = $('#cmPill');
  if (!p) {
    p = document.createElement('button');
    p.id = 'cmPill'; p.className = 'cm-pill';
    p.onclick = () => communityModal('pill');
    $('.side-foot').before(p);
  }
  const joined = cmJoined();
  p.classList.toggle('joined', joined);
  p.title = 'ROcat Discord';
  p.innerHTML = `<span class="cm-pill-ic">${ic('chat')}</span><span class="cm-pill-txt"><b>${joined ? 'ROcat Discord' : 'Join the Discord'}</b><small>${joined ? 'help, updates & looks' : 'help · updates · looks ♡'}</small></span>${joined ? '' : '<span class="cm-pill-dot"></span>'}`;
}

/* ---------------------------------------------------------------- home card */
function cmHomeCard() {
  const home = $('#page-home > div');
  if (!home || $('.cm-home', home) || (S.st.settings.community || 0) >= 1) return;
  const card = document.createElement('div');
  card.className = 'card cm-home'; card.style.setProperty('--i', 1);
  card.innerHTML = `<div class="cm-float">${cmFloat()}</div>
    <div class="cm-home-ic"><img src="img/app-icon.png" draggable="false"><span class="cm-badge">${ic('chat')}</span></div>
    <div class="cm-home-txt"><b>Come hang out with other ROcat users ₊˚</b>
      <span>Get help fast, see updates first and show off your looks in the official Discord.</span>
      <div class="cm-home-chips">${CM_PERKS.slice(0, 3).map(([i, t]) => `<span>${ic(i)}${t}</span>`).join('')}</div></div>
    <div class="cm-home-acts"><button class="btn primary" id="cmHomeJoin">${ic('chat')}Join</button>
      <button class="btn icon sm cm-x" id="cmHomeX" title="Hide">${ic('x')}</button></div>`;
  home.firstElementChild.after(card);
  $('#cmHomeJoin').onclick = () => communityModal('home');
  $('#cmHomeX').onclick = () => {
    card.classList.add('out');
    S.st.settings.community = 1; api('save_settings', { community: 1 });
    setTimeout(() => card.remove(), 350);
    toast('Hidden. The Discord is always in the sidebar ♡');
  };
}

/* ---------------------------------------------------------------- settings row */
function cmSettings() {
  const pg = $('#page-settings');
  if (!pg || $('#cmSet', pg)) return;
  const data = $$('.section-title', pg).find(t => /Data/.test(t.textContent));
  if (!data) return;
  const wrap = document.createElement('div');
  wrap.id = 'cmSet';
  wrap.innerHTML = `<div class="section-title"><span class="label">Community</span><span class="line"></span></div>
    <div class="card setting-list">${optRow('ROcat Discord', 'Help tickets, update news, suggestions and looks',
      `<button class="btn sm primary" id="cmSetJoin">${ic('chat')}${cmJoined() ? 'Open' : 'Join'}</button>`)}</div>`;
  data.before(wrap);
  $('#cmSetJoin').onclick = () => communityModal('settings');
}

function cmRefresh() {
  cmPill();
  if (S.page === 'home' && cmJoined()) $('.cm-home')?.remove();
}

/* ---------------------------------------------------------------- hooks */
(function hook() {
  // boot() copies these globals into RENDER, so wrapping them here covers every render path
  const home = renderHome, settings = renderSettings;
  renderHome = function (...a) { home(...a); cmHomeCard(); };
  renderSettings = function (...a) { settings(...a); cmSettings(); };
  const boot = window.afterBoot;
  window.afterBoot = async function () {
    cmPill();
    if (S.page === 'home') cmHomeCard();
    const st = S.st.settings, opens = (st.opens || 0) + 1;
    st.opens = opens; api('save_settings', { opens });
    if (boot) await boot();
    // one friendly invite, never on the first visits and never over another popup
    if (opens >= 3 && st.tourDone && !st.communityAsked && !cmJoined()) {
      setTimeout(() => {
        if ($('#modal').classList.contains('on') || $('.tour-ov, .tour-offer')) return;
        st.communityAsked = true; api('save_settings', { communityAsked: true });
        cmLoadInfo().then(() => communityModal('nudge'));
      }, 6000);
    }
  };
})();
