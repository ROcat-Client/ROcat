/* ROcat guided tour: dims the window, spotlights one thing at a time, skippable */
'use strict';

const TOURS = {
  alts: [
    { sel: '#brand', title: 'Two apps in one', text: 'Click the logo any time to flip between the <b>Alt manager</b> and <b>ROcat Purrfect</b>, the pretty client. Each side keeps its own theme.' },
    { page: 'accounts', sel: '#page-accounts .toolbar', title: 'Your accounts', text: 'Add accounts with the real Roblox login (or many at once), check which logins expired, and arrange every Roblox window with <b>Tile</b>.' },
    { page: 'accounts', sel: '#page-accounts .quick', title: 'Quick launch', text: 'Select accounts, paste a game and press Launch. The optimization profile decides how light each client runs.' },
    { page: 'games', sel: '#page-games .quick', title: 'Saved games', text: 'Save the games you play with ★ (here or next to any game box). They show up with their picture so you can join in one click.' },
    { page: 'presets', sel: '#page-presets .editor', title: 'Presets', text: 'Save a group of accounts with a game, server, optimization and look. Turn on a <b>Schedule</b> to launch it automatically, and share presets with friends.' },
    { page: 'servers', sel: '#page-servers .seg', title: 'Servers & following', text: 'Browse a game\'s servers and send accounts to the emptiest or best-ping one, or type a username to <b>follow a player</b>.' },
    { page: 'optimize', sel: '#page-optimize .slots', title: 'Optimization', text: 'From Slightly to Max optimized. Max keeps an alt in game using almost no CPU, RAM or screen space.' },
    { sel: '.tb-tools', title: 'Handy buttons', text: '<b>Lightbulb</b>: this tour again (F1). <b>Mini mode</b>: a small window that can stay on top (Ctrl+M). Settings lists every keyboard shortcut.' },
    { sel: '.lock-btn', title: 'Lock', text: 'Locks ROcat right away. Your saved logins need your password to open.' },
  ],
  purrfect: [
    { sel: '#brand', title: 'Welcome to Purrfect', text: 'This side is your own pretty Roblox client. Click the logo to go back to the Alt manager.' },
    { page: 'play', sel: '.acct-pick', title: 'Who\'s playing', text: 'Pick the account you play on. Friends who are in a game show up underneath, click one to join them.' },
    { page: 'play', sel: '.ml-strip', title: 'Looks', text: 'A look is a whole style: sky, cursor, font, sounds and graphics. Click one to wear it.' },
    { page: 'play', sel: '.pb-game', title: 'Game', text: 'Paste a game link, or turn on <b>Private server</b> and paste its link. Recent games are one click away.' },
    { page: 'play', sel: '#launchBig', title: 'Launch', text: 'One big button. It shows Starting, Joining and Playing, and becomes Close while you play.' },
    { page: 'looks', sel: '#page-looks .lk-grid', title: 'Edit and share looks', text: 'Hover a look and press ✎ to change it. Roll a <b>Random look</b>, or share and import looks as files.' },
    { page: 'cursors', sel: '.cur-head', title: 'Cursors', text: 'Pick a colour and every cursor follows. Seasons come in Classic and Pastel. Upload your own: it\'s checked and rebuilt so it can only be a picture.' },
    { page: 'stats', sel: '#page-stats .stats', title: 'Stats', text: 'Playtime, launches, crashes and rejoins for one account or all of them, from the past 24 hours to all time.' },
    { sel: '.tb-tools', title: 'That\'s it!', text: 'Press the lightbulb (or F1) to see this again. Settings has seasonal looks, Discord status, backups and shortcuts.' },
  ],
};

function offerTour() {
  if ($('.tour-offer') || $('#lock')) return;
  const el = document.createElement('div');
  el.className = 'tour-offer';
  el.innerHTML = `<span class="gi">${ic('bulb')}</span><div><b>New here?</b><small>Take a one-minute tour</small></div>
    <button class="btn sm" id="toLater">Later</button><button class="btn sm primary" id="toGo">Show me</button>`;
  document.body.append(el);
  const done = () => { el.classList.add('out'); setTimeout(() => el.remove(), 350); };
  $('#toLater').onclick = () => { done(); api('save_settings', { tourDone: true }); S.st.settings.tourDone = true; };
  $('#toGo').onclick = () => { done(); startTour(); };
}

function startTour() {
  if ($('.tour-ov')) return;
  $('.tour-offer')?.remove();
  closeModal(); closeDrawer(); closeMenus?.();
  if (window.F && F.mini) toggleMini(false);
  const steps = TOURS[S.mode] || TOURS.alts;
  let i = 0;
  const ov = document.createElement('div'); ov.className = 'tour-ov';
  const spot = document.createElement('div'); spot.className = 'tour-spot';
  const card = document.createElement('div'); card.className = 'tour-card';
  ov.append(spot, card);
  document.body.append(ov);
  requestAnimationFrame(() => ov.classList.add('on'));

  const finish = () => {
    ov.classList.remove('on');
    setTimeout(() => ov.remove(), 350);
    document.removeEventListener('keydown', keys, true);
    api('save_settings', { tourDone: true }); S.st.settings.tourDone = true;
  };
  const place = el => {
    const r = el.getBoundingClientRect(), pad = 8;
    const x = Math.max(6, r.left - pad), y = Math.max(6, r.top - pad);
    const w = Math.min(innerWidth - x - 6, r.width + pad * 2), h = Math.min(innerHeight - y - 6, r.height + pad * 2);
    Object.assign(spot.style, { left: x + 'px', top: y + 'px', width: w + 'px', height: h + 'px' });
    const cw = 320, ch = card.offsetHeight || 190, gap = 16;
    let cx, cy;
    if (x + w + gap + cw < innerWidth) { cx = x + w + gap; cy = y; }                     // right
    else if (x - gap - cw > 0) { cx = x - gap - cw; cy = y; }                             // left
    else if (y + h + gap + ch < innerHeight) { cx = x; cy = y + h + gap; }                // below
    else { cx = x; cy = Math.max(10, y - gap - ch); }                                     // above
    cx = Math.max(10, Math.min(innerWidth - cw - 10, cx));
    cy = Math.max(10, Math.min(innerHeight - ch - 10, cy));
    Object.assign(card.style, { left: cx + 'px', top: cy + 'px' });
  };
  const show = async n => {
    i = Math.max(0, Math.min(steps.length - 1, n));
    const st = steps[i];
    card.classList.add('swap');
    if (st.page && S.page !== st.page) { setPage(st.page); await new Promise(r => setTimeout(r, 450)); }
    let el = $(st.sel);
    if (!el || !el.offsetParent && el.id !== 'brand') {
      await new Promise(r => setTimeout(r, 400));
      el = $(st.sel);
    }
    if (!el) { if (i < steps.length - 1) return show(i + 1); return finish(); }
    el.scrollIntoView?.({ block: 'nearest' });
    card.innerHTML = `
      <div class="tc-top"><span class="tc-icon">${ic('bulb')}</span><span class="label">Step ${i + 1} of ${steps.length}</span><button class="tc-skip" id="tcSkip">Skip tour</button></div>
      <h3>${st.title}</h3><p>${st.text}</p>
      <div class="tc-foot"><div class="tc-dots">${steps.map((_, k) => `<i class="${k === i ? 'on' : k < i ? 'done' : ''}"></i>`).join('')}</div>
        ${i ? '<button class="btn sm" id="tcBack">Back</button>' : ''}<button class="btn sm primary" id="tcNext">${i === steps.length - 1 ? 'Done' : 'Next'}</button></div>`;
    place(el);
    requestAnimationFrame(() => { place(el); card.classList.remove('swap'); });
    $('#tcSkip').onclick = finish;
    $('#tcNext').onclick = () => (i === steps.length - 1 ? finish() : show(i + 1));
    const b = $('#tcBack'); if (b) b.onclick = () => show(i - 1);
  };
  const keys = e => {
    if (e.key === 'Escape') { e.stopPropagation(); finish(); }
    else if (e.key === 'ArrowRight' || e.key === 'Enter') { e.preventDefault(); i === steps.length - 1 ? finish() : show(i + 1); }
    else if (e.key === 'ArrowLeft') show(i - 1);
  };
  document.addEventListener('keydown', keys, true);
  window.addEventListener('resize', () => { const el = $(steps[i]?.sel); if (el && document.body.contains(ov)) place(el); });
  show(0);
}
