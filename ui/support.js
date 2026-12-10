/* ROcat Support: donate on Ko-fi, link Discord, community badges and ROcat Cloud */
'use strict';

ICONS.heart = '<path d="M12 21s-8-5-8-11a4.5 4.5 0 0 1 8-2.8A4.5 4.5 0 0 1 20 10c0 6-8 11-8 11z"/>';
ICONS.link = '<path d="M10 14a4 4 0 0 1 0-5.7l2.6-2.6a4 4 0 0 1 5.7 5.7l-1.3 1.3"/><path d="M14 10a4 4 0 0 1 0 5.7l-2.6 2.6a4 4 0 0 1-5.7-5.7l1.3-1.3"/>';
ICONS.unlink = '<path d="M10 14a4 4 0 0 1 0-5.7l1.3-1.3M14 10a4 4 0 0 1 0 5.7l-1.3 1.3M17.7 12.6l1.3-1.3a4 4 0 0 0-5.7-5.7M6.3 11.4 5 12.7a4 4 0 0 0 5.7 5.7M3 3l18 18"/>';
ICONS.shield = '<path d="M12 22s8-3.5 8-10V5l-8-3-8 3v7c0 6.5 8 10 8 10z"/>';

const SUP = { st: null, linking: false };
const ago2 = t => t ? ago(t) : 'never';

async function loadCloud() {
  const r = await api('cloud_status');
  if (r && r.ok) SUP.st = r;
  return SUP.st;
}

function supportAction(act) {
  if (act === 'kofi') return api('open_kofi').then(() => toast('Opening Ko-fi… thank you ♡', 'ok'));
  if (act === 'join') return api('open_discord');
  if (act === 'link') { setPage('support'); return discordLink(); }
}

async function discordLink() {
  if (SUP.linking) return;
  SUP.linking = true; renderSupport(false);
  const r = await api('discord_link');
  SUP.linking = false;
  await loadCloud();
  if (r && r.ok) {
    toast(`Linked as ${r.user?.name || 'you'} ♡`, 'ok');
    if (!r.member?.inServer) setTimeout(() => toast('Join the ROcat Discord to unlock the community badges'), 1200);
  } else if (r && r.error && !/cancel/i.test(r.error)) toast(r.error, 'err');
  renderSupport(false);
  if (window.fetchPending) fetchPending();
}

function supBadge(id, cls = '') {
  const d = typeof bDef === 'function' && BG.st ? bDef(id) : null;
  return d ? `<div class="sup-b ${cls}">${badgeSVG(d, !BG.st.unlocked[id])}</div>` : '';
}

async function renderSupport(animate) {
  const pg = $('#page-support');
  if (!SUP.st) await loadCloud();
  if (!BG.st) await loadBadges();
  const c = SUP.st || {}, linked = c.linked, u = c.user || {}, m = c.member || {};
  const roles = m.roles || [];
  const patron = Math.max(0, ...roles.filter(r => r.startsWith('patron-')).map(r => +r.split('-')[1]));
  const level = Math.max(0, ...roles.filter(r => r.startsWith('level-')).map(r => +r.split('-')[1]));
  const supporter = roles.includes('supporter');
  const date = iso => iso ? new Date(iso).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' }) : '';
  const step = (n, done, title, text, btn) => `<div class="sup-step ${done ? 'done' : ''}"><span class="sup-n">${done ? ic('check') : n}</span>
      <div class="grow"><b>${title}</b><small>${text}</small></div>${btn || ''}</div>`;
  const row = (on, label, val, btn) => `<div class="sup-row ${on ? 'on' : ''}"><span class="sup-dot">${on ? ic('check') : ''}</span><span class="grow">${label}</span><span class="muted">${val || ''}</span>${btn || ''}</div>`;
  const tiers = [1, 5, 10, 25, 50, 100];
  const former = BG.st?.former || {};

  const discordCard = SUP.linking || c.linking
    ? `<div class="sup-linking"><span class="spin"></span><div><b>Finish signing in in your browser…</b><small class="muted">Discord opened in your browser. Approve ROcat there and come back.</small></div>
        <button class="btn sm" id="supCancel">Cancel</button></div>`
    : !linked
      ? `<div class="sup-empty"><div class="sup-dc">${ic('chat')}</div><b>Link your Discord</b>
          <p class="muted">Unlocks community badges and keeps your stats and badges safe in ROcat Cloud, even if you reinstall.</p>
          <button class="btn primary" id="supLink">${ic('link')}Link Discord</button>
          ${c.error ? `<small class="sup-err">${esc(c.error)}</small>` : ''}</div>`
      : `<div class="sup-user">${u.avatar ? `<img src="${esc(u.avatar)}" referrerpolicy="no-referrer">` : `<div class="ph">${esc((u.name || '?')[0])}</div>`}
          <div class="grow"><b>${esc(u.name || 'Discord user')}</b><small class="muted">@${esc(u.username || '')} · checked ${ago2(c.checked)}</small></div>
          <button class="btn icon sm" id="supRefresh" title="Check again">${ic('refresh')}</button>
          <button class="btn icon sm" id="supUnlink" title="Unlink Discord">${ic('unlink')}</button></div>
        <div class="sup-rows">
          ${row(m.inServer, 'In the ROcat server', m.inServer ? `since ${date(m.joinedAt)}` : (former.member ? 'former member' : ''), m.inServer ? '' : `<button class="btn sm" data-act="join">Join</button>`)}
          ${row(!!m.boostingSince, 'Server booster', m.boostingSince ? `since ${date(m.boostingSince)}` : (former.booster ? 'former booster' : 'not boosting'))}
          ${row(supporter, 'Supporter', supporter ? 'thank you ♡' : (former.supporter ? 'former' : 'not yet'))}
          ${row(patron > 0, 'Monthly patron', patron ? `$${patron}/mo` : (former.patron ? 'former patron' : 'not yet'))}
          ${row(level > 0, 'Server level', level ? `level ${level}+` : 'chat to level up')}
        </div>`;

  const cloudCard = `<div class="sup-cloud-top"><span class="sup-ic">${ic('cloudIc')}</span><div class="grow"><b>ROcat Cloud</b>
      <small class="muted">${linked ? `Backed up ${ago2(c.synced)}` : 'Link Discord to turn on backups'}</small></div>
      ${linked ? `<button class="btn sm" id="supSync">${ic('refresh')}Sync now</button>` : ''}</div>
    <div class="sup-lists"><div><small>Saved in the cloud</small><span>${ic('check')}Badges & their history</span><span>${ic('check')}Playtime & all stats</span><span>${ic('check')}Settings, showcase & saved games</span></div>
      <div><small>Never leaves your PC</small><span class="no">${ic('x')}Roblox logins & cookies</span><span class="no">${ic('x')}Passwords & your ROcat lock</span><span class="no">${ic('x')}Your account list</span></div></div>
    ${linked ? `<button class="sup-del" id="supDelete">${ic('trash')}Delete my cloud data</button>` : ''}`;

  pg.innerHTML = `<div class="${stag(animate)}">
    <div class="card sup-hero" style="--i:0">
      <div class="sup-hero-b">${supBadge('supporter-1')}</div>
      <div class="sup-hero-t"><span class="tc-cat">Support ROcat</span><h2>Keep ROcat free & growing ♡</h2>
        <p class="muted">ROcat is free and open source, made in spare time. If it saves you time, you can support it on Ko-fi. Every supporter gets an exclusive badge, and monthly patrons get a tier badge.</p>
        <div class="sup-acts"><button class="btn primary sup-kofi" data-act="kofi">${ic('heart')}Support on Ko-fi</button>
          <button class="btn" data-act="join">${ic('chat')}Join the Discord</button></div></div>
    </div>
    <div class="card pad" style="--i:1;margin-top:14px"><div class="section-title"><span class="label">How supporter badges work</span><span class="line"></span></div>
      <div class="sup-steps">
        ${step(1, supporter || patron > 0 || !!former.supporter || !!former.patron, 'Donate on Ko-fi', 'Once, or monthly for a Patron tier', `<button class="btn sm" data-act="kofi">Ko-fi</button>`)}
        ${step(2, supporter || patron > 0, 'Claim your Discord role', 'On the ROcat Ko-fi page, connect Discord and claim your role')}
        ${step(3, linked, 'Link Discord here', 'Your badges unlock by themselves', linked ? '' : `<button class="btn sm primary" data-act="link">Link</button>`)}
      </div>
      <div class="sup-tiers">
        <div class="sup-t ${supporter ? 'cur' : ''}">${supBadge('supporter-1')}<b>Supporter</b><small>any one-time donation</small></div>
        ${tiers.map(t => `<div class="sup-t ${patron === t ? 'cur' : ''}">${supBadge('patron-' + t)}<b>$${t}</b><small>per month</small>${patron === t ? '<em>current</em>' : ''}</div>`).join('')}
      </div>
    </div>
    <div class="sup-grid" style="--i:2">
      <div class="card pad"><div class="section-title"><span class="label">Discord</span><span class="line"></span></div>${discordCard}</div>
      <div class="card pad"><div class="section-title"><span class="label">Backup</span><span class="line"></span></div>${cloudCard}</div>
    </div>
    <p class="sup-privacy muted">${ic('shield')}ROcat only sees your Discord name, picture and your roles in the ROcat server. It can't read your messages, friends or other servers.</p>
  </div>`;

  $$('[data-act]', pg).forEach(b => b.onclick = () => supportAction(b.dataset.act));
  $('#supLink') && ($('#supLink').onclick = discordLink);
  $('#supCancel') && ($('#supCancel').onclick = () => api('discord_link_cancel'));
  $('#supRefresh') && ($('#supRefresh').onclick = async () => {
    $('#supRefresh').classList.add('spinning');
    const r = await api('discord_refresh');
    if (r && !r.ok) toast(r.error, 'err'); else toast('Checked ✧', 'ok');
    await loadCloud(); renderSupport(false); if (window.fetchPending) fetchPending();
  });
  $('#supUnlink') && ($('#supUnlink').onclick = () => confirmModal('Unlink Discord?', 'Your badges stay. Backups stop until you link again.', 'Unlink', async () => {
    await api('discord_unlink'); await loadCloud(); renderSupport(false); toast('Discord unlinked');
  }));
  $('#supSync') && ($('#supSync').onclick = async () => {
    const b = $('#supSync'); b.disabled = true; b.innerHTML = '<span class="spin"></span>Syncing';
    const r = await api('cloud_sync');
    toast(r && r.ok ? 'Backed up ✧' : (r?.error || 'Sync failed'), r && r.ok ? 'ok' : 'err');
    await loadCloud(); renderSupport(false); if (window.fetchPending) fetchPending();
  });
  $('#supDelete') && ($('#supDelete').onclick = () => confirmModal('Delete your cloud data?', 'Removes your backup from ROcat Cloud and unlinks Discord. Everything on this PC stays.', 'Delete', async () => {
    const r = await api('cloud_delete');
    toast(r && r.ok ? 'Cloud data deleted' : (r?.error || 'Could not delete'), r && r.ok ? 'ok' : 'err');
    await loadCloud(); renderSupport(false);
  }, true));
}

function confirmModal(title, text, yes, fn, danger) {
  modal(`<h3>${esc(title)}</h3><p>${esc(text)}</p><div class="acts"><button class="btn" onclick="closeModal()">Cancel</button>
    <button class="btn ${danger ? 'danger' : 'primary'}" id="cmYes">${esc(yes)}</button></div>`);
  $('#cmYes').onclick = () => { closeModal(); fn(); };
}

/* ---------------------------------------------------------------- hooks */
(function hook() {
  RENDER.support = renderSupport;
  TITLES.support = 'Support';
  for (const side of ['alts', 'purrfect']) {
    const nav = NAV[side];
    if (!nav.some(n => n[0] === 'support')) nav.splice(nav.findIndex(n => n[0] === 'badges') + 1, 0, ['support', 'heart', 'Support']);
  }
  const push = window.rocat.push;
  window.rocat.push = msg => {
    push(msg);
    if (msg.kind === 'cloud') loadCloud().then(() => { if (S.page === 'support' && !$('#modal.on')) renderSupport(false); });
  };
})();
