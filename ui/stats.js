/* ROcat Stats: playtime, launches, crashes, rejoins... per account or all combined, over any time range */
'use strict';

ICONS.trophy = '<path d="M8 21h8M12 17v4M7 4h10v5a5 5 0 0 1-10 0zM17 5h3v2a3 3 0 0 1-3 3M7 5H4v2a3 3 0 0 0 3 3"/>';
ICONS.fire = '<path d="M12 22a7 7 0 0 0 7-7c0-4-3-6-4-9-1 2-2 3-4 3 0-2 0-4-2-6-1 4-4 6-4 12a7 7 0 0 0 7 7z"/>';
ICONS.alert = '<path d="M12 9v4M12 17h.01"/><path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/>';
ICONS.wifiOff = '<path d="M2 2l20 20M8.5 16.5a5 5 0 0 1 7 0M5 12.9a10 10 0 0 1 5.2-2.8M19 12.9a10 10 0 0 0-2.3-1.6M1.4 9a16 16 0 0 1 4.6-2.9M22.6 9A16 16 0 0 0 10.7 5M12 20h.01"/>';
ICONS.calendar = '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>';
ICONS.timer = '<circle cx="12" cy="13" r="8"/><path d="M12 9v4l2 2M9 2h6"/>';
ICONS.xCircle = '<circle cx="12" cy="12" r="10"/><path d="m15 9-6 6M9 9l6 6"/>';
ICONS.sun = '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>';
ICONS.moon = '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/>';

const STAT_RANGES = [['24h', '24h'], ['7d', '7 days'], ['30d', 'Month'], ['6m', '6 months'], ['1y', 'Year'], ['all', 'All time']];
const RANGE_WORD = { '24h': 'in the past 24 hours', '7d': 'in the past 7 days', '30d': 'in the past month', '6m': 'in the past 6 months', '1y': 'in the past year', all: 'all time' };
const SV = { aid: undefined, rng: '7d', seq: 0 };

const hrs = s => {
  s = Math.round(s || 0);
  if (s < 60) return s ? `${s}s` : '0m';
  const h = Math.floor(s / 3600), m = Math.round((s % 3600) / 60);
  if (!h) return `${m}m`;
  return h >= 100 ? `${h.toLocaleString()}h` : `${h}h ${m}m`;
};
const pct = (a, b) => b ? `${Math.round(a / b * 100)}%` : '—';
const num = n => (n || 0).toLocaleString();
const dayLabel = iso => iso ? new Date(iso + 'T12:00').toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' }) : '—';
const statAcc = id => S.st.accounts.find(a => a.id === id);

function stTile(label, value, sub, icon, tone = '', i = 0) {
  return `<div class="card stat st-tile ${tone}" style="--i:${i}"><div class="label">${label}</div><div class="n">${value}</div>${sub ? `<div class="st-sub">${sub}</div>` : ''}<div class="ic-wrap">${ic(icon)}</div></div>`;
}
function stMini(label, value, icon, hint = '') {
  return `<div class="st-mini" ${hint ? `title="${esc(hint)}"` : ''}><span class="st-mi">${ic(icon)}</span><div><small>${label}</small><b>${value}</b></div></div>`;
}

async function renderStats(animate) {
  const pg = $('#page-stats');
  if (SV.aid === undefined) SV.aid = S.mode === 'purrfect' ? (S.st.settings.clientAccount || 0) : 0;
  const accOpts = `<option value="0" ${!SV.aid ? 'selected' : ''}>All accounts</option>` +
    S.st.accounts.map(a => `<option value="${a.id}" ${a.id === SV.aid ? 'selected' : ''}>${esc(accName(a))}</option>`).join('');
  const key = S.st.accounts.map(x => x.id + accName(x)).join(',') + '|' + SV.aid;
  if (!$('#stBody', pg) || pg.dataset.key !== key) {
    pg.dataset.key = key;
    pg.innerHTML = `<div class="st-toolbar">
        <div class="st-who"><span id="stAva"></span><select class="select" id="stAcc">${accOpts}</select></div>
        ${segHTML('stRange', SV.rng, STAT_RANGES)}
      </div><div id="stBody"><div class="card empty"><span class="spin"></span></div></div>`;
    syncSegs(pg); requestAnimationFrame(() => syncSegs(pg)); setTimeout(() => syncSegs(pg), 350);
    $('#stAcc').onchange = e => { SV.aid = +e.target.value; renderStats(true); };
    $$('[data-seg="stRange"] button', pg).forEach(b => b.onclick = () => {
      SV.rng = b.dataset.v; $$('[data-seg="stRange"] button', pg).forEach(x => x.classList.toggle('on', x === b)); syncSegs(pg); renderStats(true);
    });
  }
  const a = SV.aid ? statAcc(SV.aid) : null;
  $('#stAva').innerHTML = a ? avatar(a, 'st-ava') : `<div class="ph st-ava">${ic('users')}</div>`;
  const seq = ++SV.seq;
  const r = await api('stats', SV.aid || null, SV.rng);
  if (seq !== SV.seq || !$('#stBody')) return;
  if (!r || !r.ok) { $('#stBody').innerHTML = `<div class="card empty"><b>Couldn't load stats</b><p class="muted">${esc(r?.error || '')}</p></div>`; return; }
  $('#stBody').innerHTML = statsBody(r, a, animate);
  $$('.st-acc-row', pg).forEach(row => row.onclick = () => { if (!+row.dataset.aid) return; SV.aid = +row.dataset.aid; renderStats(true); pg.scrollTop = 0; });
  if (a) loadStatSessions(a.id);
}

function statsBody(r, a, animate) {
  const who = a ? esc(accName(a)) : 'All accounts';
  const span = RANGE_WORD[r.range];
  const empty = !r.playtime && !r.launches && !r.crashes;
  const crashRate = r.sessions ? r.crashes / r.sessions : 0;
  const top = `<div class="stats" style="margin-top:0;--i:0">
      ${stTile('Playtime', hrs(r.playtime), `${hrs(r.perDay)} a day on average`, 'clock', '', 0)}
      ${stTile('Launches', num(r.launches), r.launches ? `${pct(r.joins, r.launches)} made it into a game` : 'none in this time', 'rocket', '', 1)}
      ${stTile('Crashes', num(r.crashes), r.sessions ? `${(crashRate * 100).toFixed(crashRate && crashRate < .1 ? 1 : 0)}% of sessions` : 'none, nice ♡', 'alert', r.crashes ? 'warn' : 'good', 2)}
      ${stTile('Auto-rejoins', num(r.rejoins), r.rejoins ? `${num(r.rejoinOk)} got back in` : 'no rejoins needed', 'refresh', '', 3)}
    </div>`;
  const max = Math.max(1, ...r.chart.map(c => c.seconds));
  const many = r.chart.length > 14;
  const chart = `<div class="st-chart ${many ? 'many' : ''}">${r.chart.map((c, i) => `<div class="st-col" title="${esc(c.label || c.day || '')} · ${hrs(c.seconds)}">
      <div class="st-bar-wrap"><div class="st-bar ${c.seconds ? '' : 'zero'}" style="--h:${Math.round(c.seconds / max * 100)}%;--i:${i}">${!many && c.seconds ? `<span>${hrs(c.seconds)}</span>` : ''}</div></div>
      <small>${esc(c.label)}</small></div>`).join('')}</div>`;
  const games = r.games.length ? r.games.map((g, i) => `<div class="tg"><span class="grow"><i class="st-rank">${i + 1}</i>${esc(g.name || 'Place ' + g.place)}</span><b>${hrs(g.seconds)}</b><div class="tg-bar"><i style="width:${Math.round(g.seconds / Math.max(1, r.games[0].seconds) * 100)}%"></i></div></div>`).join('')
    : '<div class="muted st-none">No games played in this time.</div>';
  const chartTitle = { '24h': 'Playtime by hour', '7d': 'Playtime by day', '30d': 'Playtime by day', '6m': 'Playtime by week', '1y': 'Playtime by month', all: 'Playtime by month' }[r.range];
  const fav = r.favoriteTime;
  const minis = [
    stMini('Sessions', num(r.sessions), 'gamepad'),
    stMini('Average session', hrs(r.avgSession), 'timer'),
    stMini('Longest session', hrs(r.longest), 'trophy'),
    stMini('Days played', num(r.activeDays), 'calendar'),
    stMini('Average join time', r.avgJoin ? `${r.avgJoin}s` : '—', 'zap', 'From launch until you are in the game'),
    stMini('Joined a game', pct(r.joins, r.launches), 'check'),
    stMini('Disconnects', num(r.disconnects), 'wifiOff'),
    stMini('Failed launches', num(r.failed), 'xCircle', 'Launches that never started, for example an expired login'),
    stMini('Rejoins that worked', pct(r.rejoinOk, r.rejoins), 'refresh'),
    stMini('Gave up rejoining', num(r.gaveUp), 'flag', 'Hit the rejoin attempt limit in Settings'),
    stMini('Games played', num(r.gamesPlayed), 'star'),
    a ? stMini('Favorite time', fav || '—', fav === 'Night' || fav === 'Evening' ? 'moon' : 'sun')
      : stMini('Most at once', r.peak ? `${r.peak} client${r.peak > 1 ? 's' : ''}` : '—', 'window', 'Most Roblox windows ROcat had open at the same time'),
  ].join('');
  const rec = r.records;
  const records = `<div class="st-recs">
    ${stMini('Total playtime', hrs(rec.allTime), 'clock')}
    ${stMini('Total launches', num(rec.allLaunches), 'rocket')}
    ${stMini('Current streak', `${rec.streak} day${rec.streak === 1 ? '' : 's'}`, 'fire', 'Days in a row with at least a minute played')}
    ${stMini('Best streak', `${rec.bestStreak} day${rec.bestStreak === 1 ? '' : 's'}`, 'fire')}
    ${stMini('Best day', rec.bestDaySec ? `${hrs(rec.bestDaySec)}` : '—', 'trophy', rec.bestDay ? dayLabel(rec.bestDay) : '')}
    ${stMini('Longest session', hrs(rec.longestSession), 'timer')}
    ${stMini('Most launches in a day', num(rec.mostLaunches), 'rocket', rec.mostLaunchesDay ? dayLabel(rec.mostLaunchesDay) : '')}
    ${stMini('Tracking since', rec.since ? dayLabel(new Date(rec.since * 1000).toISOString().slice(0, 10)) : '—', 'calendar')}
  </div>`;
  const accMax = Math.max(1, ...r.accounts.map(x => x.playtime));
  const accounts = !a ? `<div class="card pad" style="--i:4"><div class="section-title"><span class="label">Accounts</span><span class="line"></span><small class="muted">click one to see its stats</small></div>
    ${r.accounts.length ? `<div class="st-accs">${r.accounts.map((x, i) => {
      const acc = statAcc(x.aid);
      return `<div class="st-acc-row ${acc ? '' : 'gone'}" data-aid="${acc ? x.aid : 0}"><i class="st-rank">${i + 1}</i>${acc ? avatar(acc, 'st-ava sm') : `<div class="ph st-ava sm">?</div>`}
        <div class="grow"><b>${acc ? esc(accName(acc)) : 'Removed account'}</b><div class="tg-bar"><i style="width:${Math.round(x.playtime / accMax * 100)}%"></i></div></div>
        <span class="st-acc-n"><b>${hrs(x.playtime)}</b><small>${num(x.launches)} launch${x.launches === 1 ? '' : 'es'} · ${num(x.crashes)} crash${x.crashes === 1 ? '' : 'es'}</small></span></div>`;
    }).join('')}</div>` : '<div class="muted st-none">No account has played in this time.</div>'}</div>` : '';
  const sessions = a ? `<div class="card pad" style="--i:5"><div class="section-title"><span class="label">Recent sessions</span><span class="line"></span></div><div class="hist" id="stHist"><span class="spin"></span></div></div>` : '';
  return `<div class="${stag(animate)}">
    <div class="st-head" style="--i:0"><b>${who}</b><span class="muted">${span}</span>${empty ? `<span class="chip">no activity ${r.range === 'all' ? 'yet' : 'in this time'}</span>` : ''}</div>
    ${top}
    <div class="home-grid" style="--i:1">
      <div class="card pad"><div class="section-title"><span class="label">${chartTitle}</span><span class="line"></span></div>${chart}</div>
      <div class="card pad"><div class="section-title"><span class="label">Top games</span><span class="line"></span></div>${games}</div>
    </div>
    <div class="card pad" style="margin-top:14px;--i:2"><div class="section-title"><span class="label">More numbers</span><span class="line"></span></div><div class="st-minis">${minis}</div></div>
    <div class="card pad st-records" style="margin-top:14px;--i:3"><div class="section-title"><span class="label">${ic('trophy')}All-time records</span><span class="line"></span></div>${records}</div>
    <div class="st-split">${accounts}${sessions}</div>
  </div>`;
}

async function loadStatSessions(aid) {
  const hist = await api('account_history', aid);
  const el = $('#stHist'); if (!el) return;
  el.innerHTML = (Array.isArray(hist) && hist.length) ? hist.slice(0, 20).map(e => `<div class="hist-row"><span class="pill" data-s="${esc(e.status === 'Crashed' ? 'Crashed' : 'Offline')}">${esc(e.status)}</span><span class="grow">${esc(e.game || (e.place ? 'Place ' + e.place : 'Unknown'))}</span><small>${hrs(e.end - e.start)} · ${ago(e.end)}</small></div>`).join('')
    : '<div class="muted">No sessions yet.</div>';
}

/* the Stats page is on both sides now */
RENDER.stats = renderStats;
if (!NAV.alts.some(n => n[0] === 'stats')) NAV.alts.splice(NAV.alts.findIndex(n => n[0] === 'settings'), 0, ['stats', 'activity', 'Stats']);
TITLES.stats = 'Stats';
