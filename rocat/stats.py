"""Lifetime statistics: playtime, launches, crashes, rejoins... per account and combined.

Everything is kept in two small structures inside data.json:
  stats["d"]   daily buckets keyed "<account id>|YYYY-MM-DD" (kept forever, small)
  events       recent raw events [time, account id, kind] for the exact "past 24 hours" view
Session history (start/end per session) is kept separately by the engine.
"""
import copy
import datetime as _dt
import time

# bucket counters
KINDS = {
    "l": "launches", "j": "joins", "f": "failed", "c": "crashes", "dc": "disconnects",
    "r": "rejoins", "ro": "rejoinOk", "gu": "gaveUp", "s": "sessions",
}
RANGES = {"24h": 1, "7d": 7, "30d": 30, "6m": 182, "1y": 365, "all": None}
MAX_EVENTS = 6000
MAX_GAMES_PER_DAY = 20


def _day(t):
    return _dt.date.fromtimestamp(t).isoformat()


def ensure(store):
    """Create the stats store (and fill it from existing session history the first time)."""
    d = store.d
    if isinstance(d.get("stats"), dict) and d["stats"].get("v") == 1:
        d.setdefault("events", [])
        return d["stats"]
    st = {"v": 1, "d": {}, "peak": {}, "names": {}, "since": 0}
    d["stats"], d["events"] = st, d.get("events") if isinstance(d.get("events"), list) else []
    for e in reversed(d.get("history", [])):
        try:
            _add_session(st, e)
            b = _bucket(st, e["aid"], e["start"])
            b["l"] = b.get("l", 0) + 1
            if e.get("status") == "Crashed":
                b["c"] = b.get("c", 0) + 1
        except (KeyError, TypeError, ValueError):
            continue
    return st


def _bucket(st, aid, t):
    if not st["since"] or t < st["since"]:
        st["since"] = t
    return st["d"].setdefault(f"{aid}|{_day(t)}", {})


def bump(store, aid, kind, n=1, t=None, join_sec=None):
    t = t or time.time()
    with store.lock:
        st = ensure(store)
        b = _bucket(st, aid, t)
        b[kind] = b.get(kind, 0) + n
        if join_sec is not None:
            b["js"] = b.get("js", 0) + max(0, int(join_sec))
        ev = store.d["events"]
        ev.append([int(t), aid, kind] + ([int(join_sec)] if join_sec is not None else []))
        if len(ev) > MAX_EVENTS:
            del ev[:len(ev) - MAX_EVENTS]


def peak(store, running, t=None):
    if running <= 0:
        return
    with store.lock:
        st = ensure(store)
        k = _day(t or time.time())
        if running > st["peak"].get(k, 0):
            st["peak"][k] = running


def _split_days(start, end):
    """Yield (day iso, seconds) for a time span, split at midnight."""
    st, day = start, _dt.date.fromtimestamp(start)
    while st < end:
        nxt = _dt.datetime.combine(day + _dt.timedelta(days=1), _dt.time()).timestamp()
        yield day.isoformat(), min(end, nxt) - st
        st, day = min(end, nxt), day + _dt.timedelta(days=1)


def _add_session(st, e):
    aid, start, end = e["aid"], float(e["start"]), float(e["end"])
    if end <= start:
        return
    place = str(e.get("place") or "")
    if place and e.get("game"):
        st["names"][place] = str(e["game"])[:80]
    first = _bucket(st, aid, start)
    first["s"] = first.get("s", 0) + 1
    first["ls"] = max(first.get("ls", 0), int(end - start))
    for day, sec in _split_days(start, end):
        b = st["d"].setdefault(f"{aid}|{day}", {})
        b["pt"] = b.get("pt", 0) + round(sec)
        if place:
            g = b.setdefault("g", {})
            g[place] = g.get(place, 0) + round(sec)
            if len(g) > MAX_GAMES_PER_DAY:
                g.pop(min(g, key=g.get))


def record_session(store, entry):
    with store.lock:
        _add_session(ensure(store), entry)


def name_game(store, place, name):
    if place and name:
        with store.lock:
            ensure(store)["names"][str(place)] = str(name)[:80]


# ---------------------------------------------------------------- queries
def compute(store, live_rows, aid=None, rng="7d", now=None):
    """All the numbers for the Stats page. live_rows = sessions still running ({aid, place, game, start})."""
    now = now or time.time()
    rng = rng if rng in RANGES else "7d"
    with store.lock:
        st = ensure(store)
        buckets = dict(st["d"])
        peaks = dict(st["peak"])
        names = dict(st["names"])
        events = list(store.d.get("events", []))
        history = list(store.d.get("history", []))
    want = (lambda a: True) if aid is None else (lambda a: a == aid)
    today = _dt.date.fromtimestamp(now)
    live = [dict(r, end=now) for r in live_rows if want(r["aid"]) and r.get("start")]
    for r in live:
        if r.get("place") and r.get("game"):
            names.setdefault(str(r["place"]), r["game"])

    # every bucket (plus live sessions) for this account selection, keyed by day
    by_day = {}
    per_acc = {}

    def add(day, a, b):
        tgt = by_day.setdefault(day, {})
        for k, v in b.items():
            if k == "g":
                g = tgt.setdefault("g", {})
                for p, s in v.items():
                    g[p] = g.get(p, 0) + s
            elif k == "ls":
                tgt["ls"] = max(tgt.get("ls", 0), v)
            else:
                tgt[k] = tgt.get(k, 0) + v
        pa = per_acc.setdefault(a, {}).setdefault(day, {})
        for k in ("pt", "l", "c", "s"):
            if k in b:
                pa[k] = pa.get(k, 0) + b[k]

    for key, b in buckets.items():
        a_s, _, day = key.partition("|")
        try:
            a = int(a_s)
        except ValueError:
            continue
        if want(a):
            add(day, a, b)
    for r in live:
        lb = {"ls": int(now - r["start"])}
        for day, sec in _split_days(r["start"], now):
            b = {"pt": int(sec)}
            if r.get("place"):
                b["g"] = {str(r["place"]): int(sec)}
            add(day, r["aid"], b)
        first = _day(r["start"])
        by_day.setdefault(first, {})["ls"] = max(by_day[first].get("ls", 0), lb["ls"])

    days = RANGES[rng]
    if rng == "24h":
        tot, games, chart, accs, longest, sessions = _last_24h(now, events, history, live, want, names)
        peak_n = max([peaks.get(today.isoformat(), 0), peaks.get((today - _dt.timedelta(days=1)).isoformat(), 0)])
        span_days = 1
    else:
        first_day = (today - _dt.timedelta(days=days - 1)) if days else None
        sel = {k: v for k, v in by_day.items() if first_day is None or k >= first_day.isoformat()}
        tot = {}
        games = {}
        longest = 0
        for b in sel.values():
            for k, v in b.items():
                if k == "g":
                    for p, s in v.items():
                        games[p] = games.get(p, 0) + s
                elif k == "ls":
                    longest = max(longest, v)
                else:
                    tot[k] = tot.get(k, 0) + v
        sessions = tot.get("s", 0)
        chart = _chart(rng, sel, today, by_day)
        accs = {}
        for a, dd in per_acc.items():
            for day, b in dd.items():
                if first_day is None or day >= first_day.isoformat():
                    x = accs.setdefault(a, {"pt": 0, "l": 0, "c": 0})
                    for k in x:
                        x[k] += b.get(k, 0)
        peak_n = max([n for k, n in peaks.items() if first_day is None or k >= first_day.isoformat()] or [0])
        if days:
            # don't count days from before ROcat started tracking in the daily average
            tracked = (today - _dt.date.fromtimestamp(st["since"])).days + 1 if st["since"] else days
            span_days = max(1, min(days, tracked))
        else:
            first_any = min(by_day) if by_day else today.isoformat()
            span_days = max(1, (today - _dt.date.fromisoformat(first_any)).days + 1)

    pt = int(tot.get("pt", 0))
    active = sum(1 for k, b in by_day.items() if b.get("pt", 0) > 0 and _in_range(k, rng, today))
    top = sorted(games.items(), key=lambda x: -x[1])
    out = {
        "range": rng,
        "playtime": pt, "sessions": sessions, "longest": int(longest),
        "avgSession": int(pt / sessions) if sessions else 0,
        "perDay": int(pt / span_days), "activeDays": active,
        "launches": tot.get("l", 0), "joins": tot.get("j", 0), "failed": tot.get("f", 0),
        "crashes": tot.get("c", 0), "disconnects": tot.get("dc", 0),
        "rejoins": tot.get("r", 0), "rejoinOk": tot.get("ro", 0), "gaveUp": tot.get("gu", 0),
        "avgJoin": int(tot.get("js", 0) / tot["j"]) if tot.get("j") else 0,
        "peak": peak_n,
        "games": [{"place": p, "name": names.get(p, ""), "seconds": int(s)} for p, s in top[:8]],
        "gamesPlayed": len(games),
        "chart": chart,
        "accounts": sorted(({"aid": a, "playtime": int(x["pt"]), "launches": x["l"], "crashes": x["c"]}
                            for a, x in accs.items() if x["pt"] or x["l"]), key=lambda x: -x["playtime"]),
    }
    out["records"] = _records(by_day, today, st["since"], now)
    out["favoriteTime"] = _favorite_time(history, live, want)
    return out


def _in_range(day, rng, today):
    days = RANGES[rng]
    return days is None or day >= (today - _dt.timedelta(days=days - 1)).isoformat()


def _last_24h(now, events, history, live, want, names):
    since = now - 86400
    tot = {}
    for t, a, k, *x in events:
        if t >= since and want(a):
            tot[k] = tot.get(k, 0) + 1
            if x:
                tot["js"] = tot.get("js", 0) + x[0]
    hours = [0] * 24
    games, accs, longest, sessions = {}, {}, 0, 0
    for e in list(history) + live:
        if not want(e["aid"]) or e["end"] <= since:
            continue
        s, en = max(e["start"], since), e["end"]
        dur = en - s
        if e["start"] >= since and e not in live:
            sessions += 1
        longest = max(longest, int(e["end"] - e["start"]))
        tot["pt"] = tot.get("pt", 0) + dur
        p = str(e.get("place") or "")
        if p:
            games[p] = games.get(p, 0) + dur
        x = accs.setdefault(e["aid"], {"pt": 0, "l": 0, "c": 0})
        x["pt"] += dur
        while s < en:
            idx = min(23, int((s - since) // 3600))
            edge = since + (idx + 1) * 3600
            hours[idx] += min(en, edge) - s
            s = min(en, edge)
    for t, a, k, *_x in events:
        if t >= since and want(a) and k in ("l", "c"):
            x = accs.setdefault(a, {"pt": 0, "l": 0, "c": 0})
            x[k] += 1
    tot["s"] = sessions
    chart = []
    for i in range(24):
        t = since + i * 3600
        chart.append({"label": _dt.datetime.fromtimestamp(t).strftime("%H"), "seconds": int(hours[i])})
    return tot, games, chart, accs, longest, sessions


def _chart(rng, sel, today, by_day):
    if rng in ("7d", "30d"):
        n = RANGES[rng]
        out = []
        for i in range(n):
            d = today - _dt.timedelta(days=n - 1 - i)
            label = d.strftime("%a") if n == 7 else str(d.day)
            out.append({"label": label, "seconds": int(sel.get(d.isoformat(), {}).get("pt", 0)), "day": d.isoformat()})
        return out
    if rng == "6m":
        out = []
        start = today - _dt.timedelta(days=today.weekday() + 7 * 25)
        for w in range(26):
            ws = start + _dt.timedelta(days=7 * w)
            sec = sum(sel.get((ws + _dt.timedelta(days=i)).isoformat(), {}).get("pt", 0) for i in range(7))
            out.append({"label": ws.strftime("%d %b").lstrip("0") if w % 4 == 0 else "", "seconds": int(sec), "day": ws.isoformat()})
        return out
    # months
    if rng == "1y":
        months = 12
    else:
        first = min(by_day) if by_day else today.isoformat()
        f = _dt.date.fromisoformat(first)
        months = max(1, min(60, (today.year - f.year) * 12 + today.month - f.month + 1))
    out = []
    y, m = today.year, today.month
    keys = []
    for _ in range(months):
        keys.append((y, m))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    for y, m in reversed(keys):
        pre = f"{y:04d}-{m:02d}"
        sec = sum(b.get("pt", 0) for k, b in sel.items() if k.startswith(pre))
        out.append({"label": _dt.date(y, m, 1).strftime("%b"), "seconds": int(sec), "day": pre})
    return out


def _records(by_day, today, since, now):
    played = sorted(k for k, b in by_day.items() if b.get("pt", 0) >= 60)
    best = max(by_day.items(), key=lambda kv: kv[1].get("pt", 0), default=(None, {}))
    most_l = max(by_day.items(), key=lambda kv: kv[1].get("l", 0), default=(None, {}))
    # streaks of days with at least a minute played
    longest = cur = 0
    prev = None
    for k in played:
        d = _dt.date.fromisoformat(k)
        cur = cur + 1 if prev and (d - prev).days == 1 else 1
        longest, prev = max(longest, cur), d
    current = 0
    d = today
    if today.isoformat() not in set(played):
        d = today - _dt.timedelta(days=1)
    pset = set(played)
    while d.isoformat() in pset:
        current += 1
        d -= _dt.timedelta(days=1)
    return {
        "since": int(since or 0),
        "bestDay": best[0], "bestDaySec": int(best[1].get("pt", 0)),
        "mostLaunchesDay": most_l[0], "mostLaunches": most_l[1].get("l", 0),
        "longestSession": max([b.get("ls", 0) for b in by_day.values()] or [0]),
        "streak": current, "bestStreak": longest,
        "allTime": int(sum(b.get("pt", 0) for b in by_day.values())),
        "allLaunches": sum(b.get("l", 0) for b in by_day.values()),
    }


def _favorite_time(history, live, want):
    parts = {"Night": 0, "Morning": 0, "Afternoon": 0, "Evening": 0}
    for e in list(history[:3000]) + live:
        if not want(e["aid"]):
            continue
        s = e["start"]
        while s < e["end"]:
            h = _dt.datetime.fromtimestamp(s).hour
            nxt = min(e["end"], (int(s) // 3600 + 1) * 3600)
            key = "Night" if h < 6 else "Morning" if h < 12 else "Afternoon" if h < 18 else "Evening"
            parts[key] += nxt - s
            s = nxt
    best = max(parts, key=parts.get)
    return best if parts[best] > 0 else ""


# ---------------------------------------------------------------- badges
BADGE_CATS = [
    ("playtime", "Playtime", "Hours played across all your accounts", "h", [
        (1, "First Purr"), (5, "Kitten"), (10, "Curious Cat"), (25, "Playful"), (50, "Regular"),
        (100, "Dedicated"), (250, "Hooked"), (500, "Committed"), (750, "Night Shifter"), (1000, "Thousand Club"),
        (1500, "Veteran"), (2000, "Elite"), (2500, "Master"), (5000, "Grandmaster"), (7500, "Mythic"),
        (10000, "Legend"), (15000, "Immortal"), (20000, "Ascended"), (25000, "Celestial"), (35000, "Cosmic"),
        (50000, "Eternal Cat")]),
    ("army", "Alt Army", "Accounts inside a game at the same time", "x", [
        (2, "Double Trouble"), (3, "Triple Threat"), (4, "Squad"), (5, "High Five"), (6, "Pack"),
        (8, "Clowder"), (10, "Army"), (12, "Battalion"), (15, "Swarm"), (20, "Legion"),
        (25, "Horde"), (30, "Empire"), (40, "Overlord"), (50, "Cat Nation")]),
    ("streak", "Streaks", "Days in a row with at least a minute played", "d", [
        (3, "Warming Up"), (7, "Week Warrior"), (14, "Fortnight"), (21, "Habit"), (30, "Monthly Menace"),
        (60, "Unstoppable"), (90, "Season Pass"), (180, "Half-Year Hero"), (365, "Year of the Cat")]),
    ("explorer", "Explorer", "Games with 10+ hours played across all your accounts", "g", [
        (5, "Wanderer"), (10, "Explorer"), (25, "Globetrotter"), (50, "World Collector"), (100, "Multiverse")]),
    # community badges, from the ROcat Discord (needs Discord linked in ROcat)
    ("linked", "Linked", "Linked your Discord to ROcat", "l", [(1, "Linked")]),
    ("member", "Member", "Time in the ROcat Discord server", "mo", [
        (0, "Newcomer"), (1, "Regular"), (3, "Familiar Face"), (6, "Local"), (12, "One Year Strong"), (24, "Old Guard")]),
    ("booster", "Booster", "Time boosting the ROcat Discord server", "mo", [
        (0, "Booster"), (1, "Spark"), (2, "Glow"), (3, "Shine"), (6, "Radiant"), (9, "Brilliant"),
        (12, "Supernova"), (18, "Starforged"), (24, "Eternal Flame")]),
    ("chatter", "Chatter", "Your level in the ROcat Discord server", "lv", [
        (5, "Chatty"), (10, "Talkative"), (20, "Social Butterfly"), (35, "Community Star")]),
    ("supporter", "Supporter", "Supported ROcat with a donation on Ko-fi", "s", [(1, "Supporter")]),
    ("patron", "Patron", "Supporting ROcat every month on Ko-fi", "$", [
        (1, "Coffee Patron"), (5, "Snack Patron"), (10, "Lunch Patron"), (25, "Feast Patron"),
        (50, "Grand Patron"), (100, "Royal Patron")]),
]
COMMUNITY_CATS = {"linked", "member", "booster", "chatter", "supporter", "patron"}
FORMER_CATS = {"member", "booster", "supporter", "patron"}
SECRET_CATS = {"explorer"}
EXPLORER_SEC = 10 * 3600


def badge_defs():
    out = []
    for cat, _title, _desc, unit, tiers in BADGE_CATS:
        for i, (need, name) in enumerate(tiers):
            out.append({"id": f"{cat}-{need}", "cat": cat, "tier": i, "tiers": len(tiers), "need": need,
                        "name": name, "unit": unit})
    return out


BADGE_IDS = {d["id"] for d in badge_defs()}


def peak_ingame(store, n):
    if n <= 0:
        return
    with store.lock:
        st = ensure(store)
        if n > st.get("peakGame", 0):
            st["peakGame"] = n


def badge_values(store, live_rows=(), now=None):
    """Current progress for every badge category (all accounts combined)."""
    now = now or time.time()
    with store.lock:
        st = ensure(store)
        buckets = list(st["d"].items())
        peak_game = st.get("peakGame", 0)
    total, games, days = 0, {}, {}
    for key, b in buckets:
        pt = b.get("pt", 0)
        total += pt
        if pt:
            day = key.partition("|")[2]
            days[day] = days.get(day, 0) + pt
        for p, s in (b.get("g") or {}).items():
            games[p] = games.get(p, 0) + s
    for r in live_rows:
        if r.get("start"):
            sec = now - r["start"]
            total += sec
            if r.get("place"):
                games[str(r["place"])] = games.get(str(r["place"]), 0) + sec
            for day, s in _split_days(r["start"], now):
                days[day] = days.get(day, 0) + s
    best = cur = 0
    prev = None
    for k in sorted(d for d, s in days.items() if s >= 60):
        d = _dt.date.fromisoformat(k)
        cur = cur + 1 if prev and (d - prev).days == 1 else 1
        best, prev = max(best, cur), d
    out = {"playtime": round(total / 3600, 2), "army": peak_game, "streak": best,
           "explorer": sum(1 for s in games.values() if s >= EXPLORER_SEC)}
    with store.lock:
        disc = copy.deepcopy(ensure(store).get("disc") or {})
    out.update(disc_values(disc, now))
    return out


def check_badges(store, live_rows=(), now=None):
    """Unlocks every badge whose goal is reached. Returns the newly unlocked ids (oldest tier first)."""
    vals = badge_values(store, live_rows, now)
    new = []
    with store.lock:
        st = ensure(store)
        got = st.setdefault("badges", {})
        pending = st.setdefault("badgesNew", [])
        for d in badge_defs():
            if d["id"] not in got and vals[d["cat"]] >= d["need"]:
                got[d["id"]] = int(now or time.time())
                pending.append(d["id"])
                new.append(d["id"])
    return new


def badges_state(store, live_rows=()):
    vals = badge_values(store, live_rows)
    with store.lock:
        st = ensure(store)
        got = dict(st.get("badges", {}))
        pending = list(st.get("badgesNew", []))
        disc = copy.deepcopy(st.get("disc") or {})
    cats = [{"id": c, "title": t, "desc": d, "secret": c in SECRET_CATS, "community": c in COMMUNITY_CATS}
            for c, t, d, _u, _x in BADGE_CATS]
    return {"defs": badge_defs(), "cats": cats, "values": vals, "unlocked": got, "pending": pending,
            "former": disc_former(disc), "discord": bool(disc.get("linked"))}


def badges_seen(store, ids):
    with store.lock:
        st = ensure(store)
        drop = set(ids or [])
        st["badgesNew"] = [i for i in st.get("badgesNew", []) if i not in drop]


# ---------------------------------------------------------------- Discord roles -> community badges
MONTH = 30.44 * 86400


def _ts(iso):
    try:
        return _dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp()
    except (AttributeError, ValueError):
        return None


def disc_update(store, member, now=None):
    """Remember what the Discord check saw. Badges never get taken away; lapsed ones become 'former'."""
    now = int(now or time.time())
    roles = set(member.get("roles") or [])
    with store.lock:
        st = ensure(store)
        d = st.setdefault("disc", {})
        d.setdefault("linked", now)

        def track(key, active, since=None, best=None):
            x = d.get(key)
            if not active and not x:
                return
            x = d.setdefault(key, {})
            if active:
                x.setdefault("first", now)
                x["last"] = now
                if since:
                    x["since"] = since
                    t = _ts(since)
                    if t:
                        x["first"] = min(x["first"], int(t))     # the real start date from Discord
            x["active"] = bool(active)
            if best is not None:
                x["best"] = max(x.get("best", -1), best)

        joined = _ts(member.get("joinedAt")) if member.get("inServer") else None
        track("member", bool(joined), member.get("joinedAt"), int((now - joined) // MONTH) if joined else None)
        boost = _ts(member.get("boostingSince")) if member.get("inServer") else None
        track("booster", bool(boost), member.get("boostingSince"), int((now - boost) // MONTH) if boost else None)
        track("supporter", "supporter" in roles, best=1 if "supporter" in roles else None)
        tiers = [int(r.split("-")[1]) for r in roles if r.startswith("patron-") and r.split("-")[1].isdigit()]
        track("patron", bool(tiers), best=max(tiers) if tiers else None)
        if tiers:
            d["patron"]["cur"] = max(tiers)
        levels = [int(r.split("-")[1]) for r in roles if r.startswith("level-") and r.split("-")[1].isdigit()]
        if levels:
            d["level"] = max(d.get("level", 0), max(levels))


def disc_values(d, now=None):
    now = now or time.time()
    out = {"linked": 1 if d.get("linked") else 0, "chatter": d.get("level", 0)}
    for key in ("member", "booster"):
        x = d.get(key) or {}
        best = x.get("best", -1)
        if x.get("active") and _ts(x.get("since")):
            best = max(best, int((now - _ts(x["since"])) // MONTH))   # keeps growing between checks
        out[key] = best
    out["supporter"] = (d.get("supporter") or {}).get("best", 0)
    out["patron"] = (d.get("patron") or {}).get("best", 0)
    return out


def disc_former(d):
    """Categories you had before but not right now, with when."""
    out = {}
    for key in FORMER_CATS:
        x = d.get(key)
        if x and not x.get("active") and x.get("first"):
            out[key] = {"from": x["first"], "to": x.get("last", x["first"])}
    return out


def disc_merge(local, remote):
    """Cloud copy of the Discord history: keep the earliest 'first', best tiers; the live check decides 'active'."""
    if not isinstance(remote, dict):
        return
    d = local.setdefault("disc", {})
    if isinstance(remote.get("linked"), (int, float)):
        d["linked"] = min(d.get("linked") or remote["linked"], remote["linked"])
    if isinstance(remote.get("level"), int):
        d["level"] = max(d.get("level", 0), remote["level"])
    for key in FORMER_CATS:
        r = remote.get(key)
        if not isinstance(r, dict):
            continue
        x = d.get(key)
        if not x:
            d[key] = {k: r[k] for k in ("first", "last", "best", "since", "active", "cur") if k in r}
            continue
        if isinstance(r.get("first"), (int, float)):
            x["first"] = min(x.get("first") or r["first"], r["first"])
        if isinstance(r.get("last"), (int, float)):
            x["last"] = max(x.get("last") or 0, r["last"])
        if isinstance(r.get("best"), int):
            x["best"] = max(x.get("best", -1), r["best"])
