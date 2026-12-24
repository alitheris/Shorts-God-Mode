#!/usr/bin/env python3
"""The learning loop: log every short, score it, see what works, plan the next batch.

  python lab.py init   LAB --brand "Name"
  python lab.py labels                # the tag words the lab knows
  python lab.py add    LAB --title "..." --planned --hook question --structure curiosity-sandwich --topic "..." [more tags]
  python lab.py edit   LAB V001 --posted 2027-01-05 --url https://... [any tag to change]
  python lab.py score  LAB V001 --platform youtube --hours 72 --views 8400 [--stayed 68 --avg-pct 81 ...]
  python lab.py import LAB results.csv  # load a spreadsheet of past videos (columns are matched by name)
  python lab.py report LAB            # what is working, what is not, what to change
  python lab.py next   LAB --n 10     # plan the next batch from the evidence
  python lab.py pace   LAB            # progress to the monthly view and money targets
  python lab.py show   LAB V001       # one video: numbers and diagnosis

LAB is a folder you keep, for example ~/ShortsLab/my-brand. Standard library only.

How it judges: views are heavy-tailed, so one hit can make a bad format look
great. Each video is compared with the normal (median) video of the same account
and platform on a log scale. All tags are then weighed together (ridge
regression), so when two tags keep appearing in the same videos they share the
credit instead of both taking all of it. Small samples are pulled toward
"normal", and a tag needs 4 videos before it is praised or dropped.
"""
import argparse
import csv
import datetime as dt
import json
import math
import random
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path

for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

TAGS = {
    "hook": ["question", "impossible-fact", "contradiction", "stakes-warning", "story-open", "call-out",
             "result-first", "experiment", "comparison", "visual-shock"],
    "structure": ["curiosity-sandwich", "clue-product", "experiment-demo", "list-of-three", "story-turn",
                  "myth-flip", "before-after", "comment-reply"],
    "bridge": ["clue", "tool-behind-this-video", "experiment-instrument", "villain-weakness", "shortcut",
               "origin-story", "proof-on-screen", "list-item", "consequence-fix", "none"],
    "emotion": ["awe", "fear", "money", "anger", "humour", "belonging", "status", "relief"],
    "visual": ["talking-head", "faceless-broll", "screen-demo", "animation", "text-only", "street", "ai-visuals"],
    "cta": ["comment-word", "send-message", "search-name", "profile-link", "related-video", "follow", "none"],
}
FREE_TAGS = ["topic", "audience", "voice"]
METRICS = ["views", "stayed", "avg_pct", "likes", "comments", "shares", "saves", "follows", "clicks", "signups",
           "sales", "revenue", "drop_at"]
K = 3.0          # prior strength; 3 and the 80% line below were picked by simulation (see learning-loop.md)
MIN_SD = 0.35    # log10 views; stops tiny samples from looking certain
MONTH_TARGET, VIDEO_TARGET = 1_000_000, 10_000


def load(lab):
    p = Path(lab).expanduser() / "videos.json"
    if not p.exists():
        sys.exit(f"No lab at {p.parent}. Create it first: python lab.py init \"{lab}\" --brand \"Name\"")
    return p, json.loads(p.read_text(encoding="utf-8"))


def store(p, db):
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(db, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(p)


def length_band(sec):
    return None if not sec else "under-20s" if sec < 20 else "20-35s" if sec < 35 else "35-50s" if sec < 50 else "50s-plus"


def tags_of(v):
    t = {k: v["tags"][k] for k in list(TAGS) + FREE_TAGS if v["tags"].get(k)}
    if length_band(v.get("seconds")):
        t["length"] = length_band(v["seconds"])
    return t


def reading(v, platform):
    """The reading closest to 72 hours, so young and old videos are compared fairly."""
    rs = [r for r in v["readings"] if r["platform"] == platform and r.get("views") is not None and r["hours"] >= 24]
    return min(rs, key=lambda r: abs(math.log(r["hours"] / 72))) if rs else None


def latest(v, platform):
    rs = [r for r in v["readings"] if r["platform"] == platform]
    return max(rs, key=lambda r: r["hours"]) if rs else None


def platforms(db):
    return sorted({r["platform"] for v in db["videos"] for r in v["readings"]})


def scored(db):
    """[(video, lift)] where lift is log10(views / normal video), averaged over platforms."""
    lifts, normal = defaultdict(list), {}
    for pf in platforms(db):
        got = [(v["id"], reading(v, pf)) for v in db["videos"]]
        got = [(i, r["views"]) for i, r in got if r]
        if len(got) < 3:
            continue
        normal[pf] = st.median(x for _, x in got)
        for i, x in got:
            lifts[i].append(math.log10((x + 1) / (normal[pf] + 1)))
    return [(v, st.mean(lifts[v["id"]])) for v in db["videos"] if v["id"] in lifts], normal


def short(text, width):
    """Cut a title at a word, not in the middle of one."""
    return text if len(text) <= width else text[:width].rsplit(" ", 1)[0] + "..."


def phi(z):
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def solve(A, B):
    """Gauss-Jordan for A X = B with several right-hand sides. A is small and positive definite."""
    n = len(A)
    M = [A[i][:] + B[i][:] for i in range(n)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        d = M[c][c]
        M[c] = [x / d for x in M[c]]
        for r in range(n):
            if r != c and M[r][c]:
                f = M[r][c]
                M[r] = [x - f * y for x, y in zip(M[r], M[c])]
    return [row[n:] for row in M]


def tag_stats(sc):
    """{(tag, value): estimate}. Every tag starts at "no effect" with the weight of K normal videos."""
    if not sc:
        return {}, MIN_SD
    ys = [l for _, l in sc]
    sd = max(st.pstdev(ys) if len(ys) > 1 else MIN_SD, MIN_SD)
    rows = [set(tags_of(v).items()) for v, _ in sc]
    # A topic used once only describes that one video. Left in, it takes credit away from tags that repeat.
    seen = Counter(k for r in rows for k in r)
    rows = [{k for k in r if k[0] not in FREE_TAGS or seen[k] > 1} for r in rows]
    keys = sorted(set().union(*rows)) if rows else []
    m = len(keys) + 1  # last column: the account's own average
    X = [[1.0 if k in r else 0.0 for k in keys] + [1.0] for r in rows]
    A = [[sum(x[i] * x[j] for x in X) + ((K if i < m - 1 else 0.1) if i == j else 0.0) for j in range(m)] for i in range(m)]
    rhs = [[sum(x[i] * y for x, y in zip(X, ys))] + [1.0 if i == j else 0.0 for j in range(m)] for i in range(m)]
    sol = solve(A, rhs)
    out = {}
    for i, key in enumerate(keys):
        idx = [n for n, r in enumerate(rows) if key in r]
        mean, se = sol[i][0], sd * math.sqrt(max(sol[i][1 + i], 1e-9))
        # Which other tag shows up in nearly all the same videos? Then the numbers cannot separate them.
        twins = [k2 for k2 in keys if k2[0] != key[0] and len(idx) >= 2
                 and len([1 for n in range(len(rows)) if (key in rows[n]) == (k2 in rows[n])]) / len(rows) >= 0.85]
        out[key] = {"n": len(idx), "mean": mean, "se": se, "x": 10 ** mean, "p_better": phi(mean / se),
                    "raw_x": 10 ** st.mean(ys[n] for n in idx), "twins": twins}
    return out, sd


def verdict(s):
    if s["n"] < 4:
        return "too early"
    if s["p_better"] >= 0.80:
        return "DO MORE"
    if s["p_better"] <= 0.20:
        return "CUT OR REWORK"
    return "keep testing"


def diagnose(r, v, normal=None):
    """Metric pattern -> most likely cause. Thresholds are working rules, not laws; see references/learning-loop.md."""
    out = []
    g = r.get
    sec = v.get("seconds") or 0
    if g("stayed") is not None:
        if g("stayed") < 60:
            out.append("HOOK: under 60% stayed. The first frame or first line failed. Keep the body, write 3 new openings.")
        elif g("stayed") < 70:
            out.append("HOOK: 60 to 70% stayed is workable. Sharpen the first frame and cut the first line shorter.")
    if g("avg_pct") is not None:
        goal = 95 if sec and sec < 20 else 85 if sec and sec < 35 else 75
        if g("avg_pct") < goal - 15:
            out.append(f"BODY: {g('avg_pct')}% watched, aim near {goal}% at this length. Cut a beat or move a payoff earlier.")
    bridge = v.get("bridge_at")
    if g("drop_at") is not None and bridge:
        if bridge[0] - 1 <= g("drop_at") <= bridge[1] + 1:
            out.append("BRIDGE: people leave during the product. Shorten it, or make the product the clue to the answer.")
        elif g("drop_at") > bridge[1]:
            out.append("RE-HOOK: they survived the product and left after it. The line after the bridge is not pulling.")
    views = g("views") or 0
    if views >= 1000:
        if g("shares") is not None and g("shares") / views < 0.002:
            out.append("SHARE: almost nobody sent it on. Add one fact people would repeat to a friend.")
        if g("clicks") is not None:
            if g("clicks") / views < 0.001:
                out.append("CTA OR AUDIENCE: views without clicks. Wrong viewers, or the next step is unclear.")
            elif g("clicks") >= 50 and not (g("sales") or g("signups")):
                out.append("PAGE OR OFFER: clicks without signups or sales. Fix the page, price or payment, not the script.")
        if g("signups") and g("signups") >= 30 and g("sales") == 0:
            out.append("OFFER: signups but no buyers. Check payment methods, price and the first-use experience.")
    small = views < 1.5 * normal if normal else views < VIDEO_TARGET
    if normal and views >= 3 * normal:
        out.append(f"BREAKOUT: {views / normal:.1f} times your normal. Make 3 variations with new subjects before trying anything else.")
    if g("stayed") and g("avg_pct") and g("stayed") >= 70 and g("avg_pct") >= 85 and small:
        out.append("TOPIC: people who saw it liked it, but it spread little. Keep the craft, pick a broader subject.")
    return out or ["No clear problem in these numbers. Add stayed %, average % viewed, shares and clicks for a better read."]


ALIASES = {
    "title": ["title", "video", "name"], "platform": ["platform"], "seconds": ["seconds", "length", "duration", "secs"],
    "hours": ["hours", "hours_since_post", "age_hours"], "posted": ["posted", "date", "published"],
    "views": ["views", "plays"], "stayed": ["stayed", "stayed_pct", "stayed_to_watch", "viewed_pct", "viewed_vs_swiped"],
    "avg_pct": ["avg_pct", "avg_watched_pct", "average_percentage_viewed", "retention"],
    "url": ["url", "link"],
}


def import_csv(db, file):
    """One row per video per platform. Unknown columns are reported, never guessed."""
    with open(file, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        sys.exit("The file has no rows.")
    cols = {re_key(c): c for c in rows[0] if c}
    want = {k: next((cols[a] for a in ALIASES.get(k, [k]) if a in cols), None)
            for k in ["title", "platform", "seconds", "hours", "posted", "url"] + METRICS + list(TAGS) + FREE_TAGS}
    if not want["title"] or not want["views"]:
        sys.exit(f"Need at least a title and a views column. Found: {', '.join(cols)}")

    def num(row, key):
        raw = (row.get(want[key]) or "").replace(",", "").replace("%", "").strip() if want[key] else ""
        try:
            return float(raw)
        except ValueError:
            return None

    byname = {v["title"].lower(): v for v in db["videos"]}
    new = 0
    for row in rows:
        title = (row.get(want["title"]) or "").strip()
        views = num(row, "views")
        if not title or views is None:
            continue
        v = byname.get(title.lower())
        if not v:
            new += 1
            v = {"id": f"V{len(db['videos']) + 1:03d}", "title": title, "posted": (row.get(want["posted"]) or "") if want["posted"] else "",
                 "seconds": num(row, "seconds"), "bridge_at": None, "script": None,
                 "urls": [row[want["url"]]] if want["url"] and row.get(want["url"]) else [],
                 "tags": {t: row[want[t]].strip() for t in list(TAGS) + FREE_TAGS if want[t] and (row.get(want[t]) or "").strip()},
                 "readings": []}
            db["videos"].append(v)
            byname[title.lower()] = v
        for t in list(TAGS) + FREE_TAGS:  # a later file may add or correct tags
            if want[t] and (row.get(want[t]) or "").strip():
                v["tags"][t] = row[want[t]].strip()
        r = {"platform": ((row.get(want["platform"]) or "youtube") if want["platform"] else "youtube").strip().lower(),
             "hours": num(row, "hours") or 72.0, "read_on": dt.date.today().isoformat()}
        r.update({m: num(row, m) for m in METRICS if num(row, m) is not None})
        v["readings"] = [q for q in v["readings"] if not (q["platform"] == r["platform"] and q["hours"] == r["hours"])] + [r]
    used = {c for c in want.values() if c}
    print(f"Imported {len(rows)} rows, {new} new videos.")
    for t in TAGS:
        odd = sorted({v["tags"][t] for v in db["videos"] if v["tags"].get(t)} - set(TAGS[t]))
        if odd:
            print(f"note: {t} labels the lab does not know: {', '.join(odd)}. Fine to keep, or map them to: {', '.join(TAGS[t])}")
    if not want["hours"]:
        print("note: no 'hours' column, so every row was treated as 72 hours old.")
    extra = [c for c in rows[0] if c and c not in used]
    if extra:
        print("Columns not used: " + ", ".join(extra))


def re_key(c):
    return "_".join(c.strip().lower().replace("%", " pct ").replace("-", " ").split())


def health(sc):
    """Decide between: repeat winners, keep testing, or change the whole system."""
    n = len(sc)
    if n < 10:
        return "LEARNING", f"{n} of 10 videos scored. Keep variety high. Do not judge any format yet."
    ordered = [l for _, l in sc]
    recent, before = ordered[-6:], ordered[:-6]
    if len(before) >= 6 and st.median(recent) < st.median(before) - 0.3:
        return "FADING", ("The last 6 videos run at under half of your earlier normal. Check first whether similar accounts "
                          "dipped too (platform change). If not, the pattern is worn out: change the visual format and the topic together, and keep only the best hook type.")
    if max(ordered) < math.log10(3):
        return "STUCK", ("10+ videos and none reached 3x your normal. Small hook edits will not fix this. "
                         "Change the system: new topic area AND new visual format AND a different structure for the next 6.")
    return "WORKING", "You have breakouts. Spend most of the next batch on close variations of them."


def report(db):
    sc, normal = scored(db)
    if not sc:
        return print("Not enough scored videos. Log at least 3 per platform, 24+ hours after posting (72 is best).")
    print("Normal video (median at about 72h): " + ", ".join(f"{p} {int(x):,}" for p, x in normal.items()))
    state, why = health(sc)
    print(f"\nSTATE: {state}. {why}\n\nVideos, best first (x = times your normal):")
    rank = sorted(sc, key=lambda t: -t[1])
    shown = rank[:5] + [t for t in rank[-3:] if t not in rank[:5]]
    for v, l in shown:
        print(f"  {v['id']}  x{10 ** l:<6.1f} {short(v['title'], 60)}  [{', '.join(tags_of(v).values())}]")
    stats, _ = tag_stats(sc)
    print("\nTags (x is the careful estimate, pulled toward normal when the sample is small):")
    for key, s in sorted(stats.items(), key=lambda kv: (kv[0][0], -kv[1]["mean"])):
        twin = "  (cannot be separated from " + ", ".join(t[1] for t in s["twins"][:2]) + ")" if s["twins"] else ""
        word = verdict(s)
        if word == "keep testing" and s["p_better"] >= 0.75 and any(stats[t]["p_better"] >= 0.75 for t in s["twins"]):
            word = "DO MORE as a pair"  # both parts of a pair that always came together share the credit
        print(f"  {key[0]:<10}{key[1]:<26} n={s['n']:<3} x{s['x']:<5.2f} chance better than normal {s['p_better']:.0%}  {word}{twin}")
    for note in cautions(db, sc, stats):
        print("note: " + note)
    money(db)


def cautions(db, sc, stats):
    """Two ways the tag table misleads: a low-view format that sells, and pictures that always came with their own subjects."""
    out = []
    sales = {v["id"]: totals(db, v)["sales"] for v, _ in sc}
    for (dim, val), s in stats.items():
        mine = sum(sales[v["id"]] for v, _ in sc if tags_of(v).get(dim) == val)
        if dim in ("visual", "topic") and s["mean"] < 0 and s["n"] >= 3 and mine >= 2 and mine >= sum(sales.values()) / 3:
            out.append(f"{dim} {val} gets few views but brought {mine:.0f} of {sum(sales.values()):.0f} sales. Do not drop it: keep a few as short sales videos.")
    pics = defaultdict(set)
    for v, _ in sc:
        t = tags_of(v)
        if t.get("visual") and t.get("topic"):
            pics[t["visual"]].add(t["topic"])
    if len(sc) >= 10 and sum(bool(v["tags"].get("topic")) for v, _ in sc) < len(sc) / 2:
        out.append("most videos have no topic tag, so nobody can say if the pictures or the subject did it. Add topics with: lab.py edit LAB V001 --topic ...")
    if len(pics) > 1 and len(sc) >= 10:
        for val, topics in pics.items():
            n = stats.get(("visual", val), {}).get("n", 0)
            if n >= 4 and not any(topics & other for k, other in pics.items() if k != val):
                out.append(f"every {val} video had subjects no other format had, so nobody can say if the pictures or the subject did it. Make one winning subject in another format.")
    return out


def totals(db, v):
    rs = [r for r in (latest(v, p) for p in platforms(db)) if r]
    return {m: sum(r.get(m) or 0 for r in rs) for m in ("views", "clicks", "signups", "sales", "revenue")}


def money(db):
    rows = [(v, totals(db, v)) for v in db["videos"] if v["readings"]]
    if not any(t["clicks"] or t["signups"] or t["sales"] or t["revenue"] for _, t in rows):
        return print("\nMoney: nothing logged. Use one tracked link per video and add --clicks --signups --sales --revenue.")
    print("\nReach against money, by kind of video:")
    print(f"  {'':<34}{'videos':>6}{'views':>10}{'clicks':>8}{'per 1k':>8}{'signups':>9}{'sales':>7}{'revenue':>9}")
    for dim in ("visual", "topic", "structure", "hook"):
        groups = defaultdict(list)
        for v, t in rows:
            if v["tags"].get(dim):
                groups[v["tags"][dim]].append(t)
        if len(groups) < 2:
            continue
        for val, ts in sorted(groups.items(), key=lambda kv: -sum(t["views"] for t in kv[1])):
            z = {m: sum(t[m] for t in ts) for m in ts[0]}
            print(f"  {dim + ' ' + val:<34.34}{len(ts):>6}{z['views']:>10,.0f}{z['clicks']:>8,.0f}{1000 * z['clicks'] / max(z['views'], 1):>8.1f}"
                  f"{z['signups']:>9,.0f}{z['sales']:>7,.0f}{z['revenue']:>9,.0f}")
    print("Videos that brought buyers (a small video that sells beats a big one that does not):")
    best = sorted(rows, key=lambda r: (r[1]["revenue"], r[1]["sales"], r[1]["signups"], r[1]["clicks"]), reverse=True)
    for v, t in best[:5]:
        print(f"  {v['id']}  sales {t['sales']:.0f}  clicks {t['clicks']:.0f}  per 1k views {1000 * t['clicks'] / max(t['views'], 1):.1f}  {short(v['title'], 50)}")
    sales = sum(t["sales"] for _, t in rows)
    if sales < 20:
        print(f"  Only {sales:.0f} sales logged: enough to notice a direction, too few to rank videos.")


def click_rate(db, v):
    """Clicks per 1,000 views, steadied for small videos. None when clicks were never logged."""
    rs = [r for r in (latest(v, p) for p in platforms(db)) if r and r.get("clicks") is not None]
    if not rs:
        return None
    return 1000 * (sum(r["clicks"] for r in rs) + 1) / (sum(r["views"] for r in rs) + 1000)


def plan(db, n):
    """REPEAT a winner, MERGE the best parts, CROSS a seller with a reach format, EXPLORE something untried."""
    sc, _ = scored(db)
    stats, sd = tag_stats(sc)
    rng = random.Random(len(db["videos"]) * 1000 + len(sc))
    state, why = health(sc)
    print(f"STATE: {state}. {why}\n")
    ranked = [v for v, l in sorted(sc, key=lambda t: -t[1]) if l > math.log10(1.5)]
    rates = [(click_rate(db, v), v) for v, _ in sc]
    rates = sorted([x for x in rates if x[0] is not None], key=lambda x: -x[0])
    sold = [v for _, v in rates if sum((latest(v, p) or {}).get("sales") or 0 for p in platforms(db))]
    sellers = (sold + [v for _, v in rates if v not in sold])[:2]
    clicks = sum(totals(db, v)["clicks"] for v, _ in sc)
    if sellers and clicks >= 20 and totals(db, sellers[0])["clicks"] >= clicks / 5:
        sellers = sellers[:1]  # one subject clearly brings the buyers, so it gets every CROSS slot
    share = {"LEARNING": (0, 0, 0), "WORKING": (.3, .2, .3), "FADING": (.2, .2, .2), "STUCK": (0, .1, .2)}[state]
    n_rep, n_mer, n_cross = (round(n * x) for x in share)
    if not ranked:
        n_rep = n_mer = n_cross = 0
    if not sellers:
        n_mer, n_cross = n_mer + n_cross, 0
    used = {d: {v["tags"].get(d): 0 for v, _ in sc} for d in TAGS}
    for v in db["videos"]:
        for d in TAGS:
            if v["tags"].get(d):
                used[d][v["tags"][d]] = used[d].get(v["tags"][d], 0) + 1
    recent = {d: {v["tags"].get(d) for v, _ in sc[-6:]} for d in TAGS}
    lines = []

    def best(dim):
        """Thompson draw over values already tried: good ones come up most, close ones still get a turn."""
        known = [(rng.gauss(x["mean"], x["se"]), k[1]) for k, x in stats.items() if k[0] == dim and x["mean"] > 0]
        return max(known)[1] if known else None

    def fresh(dim, avoid=()):
        pool = [x for x in TAGS[dim] if x not in avoid and x != "none"] or TAGS[dim]
        low = min(used[dim].get(x, 0) for x in pool)
        pick = rng.choice([x for x in pool if used[dim].get(x, 0) == low])
        used[dim][pick] = used[dim].get(pick, 0) + 1
        return pick

    def fmt(t):
        return "  ".join(f"{k}={val}" for k, val in t.items() if val)

    for i in range(n_rep):
        w = ranked[i % min(len(ranked), 4)]
        t = {k: val for k, val in w["tags"].items() if k in TAGS}
        lines.append(f"REPEAT   {w['id']} \"{short(w['title'], 44)}\": same format, new subject, new first line.  {fmt(t)}")
    dims = ("hook", "structure", "bridge", "emotion", "visual")
    seen = {tuple(v["tags"].get(d) for d in dims) for v in ranked}  # a merge that equals a winner is only a repeat
    for i in range(n_mer):
        for _ in range(12):
            t = {d: best(d) for d in dims}
            if tuple(t.values()) not in seen:
                break
        if not any(t.values()) or tuple(t.values()) in seen:
            break  # nothing proven left to merge; the slot goes to exploring
        seen.add(tuple(t.values()))
        lines.append(f"MERGE    best parts of different winners.  {fmt(t)}")
    for i in range(n_cross):
        s_, r_ = sellers[i % len(sellers)], ranked[i % len(ranked)]
        if s_ is r_ and len(ranked) > 1:
            r_ = ranked[(i + 1) % len(ranked)]
        lines.append(f"CROSS    the subject of {s_['id']} \"{short(s_['title'], 34)}\" (brings buyers) told in the format of {r_['id']} "
                     f"\"{short(r_['title'], 34)}\" (brings views).")
    if sellers and n >= 5 and len(lines) < n:
        lines.append(f"SALES    10 to 25 seconds, built from {sellers[0]['id']} \"{short(sellers[0]['title'], 34)}\": the viewer's problem first, "
                     "the product working by second 5, one clear next step. Judge it on clicks, not views.")
    while len(lines) < n:
        t = {d: fresh(d, recent[d] if state in ("STUCK", "FADING") and d in ("visual", "structure") else ())
             for d in ("hook", "structure", "bridge", "emotion", "visual")}
        if state == "WORKING":  # change one or two things, keep the visual that already works
            t["visual"] = best("visual") or t["visual"]
        lines.append(f"EXPLORE  {fmt(t)}")
    for i, l in enumerate(lines[:n], 1):
        print(f"{i:>2}. {l}")
    print("\nThese are briefs, not orders. The planner knows your numbers but not your product, so swap any"
          "\ntag that does not fit the story, the product or what can be filmed.")


def pace(db):
    today = dt.date.today()
    month = today.isoformat()[:7]
    vids = [v for v in db["videos"] if (v.get("posted") or "")[:7] == month]
    per = [(v, sum((latest(v, p) or {}).get("views") or 0 for p in platforms(db))) for v in vids]
    total = sum(x for _, x in per)
    last = (dt.date(today.year + today.month // 12, today.month % 12 + 1, 1) - dt.timedelta(days=1)).day
    left = last - today.day
    print(f"{month}: {total:,} of {MONTH_TARGET:,} views from {len(vids)} videos. {left} days left.")
    allv = [sum((latest(v, p) or {}).get("views") or 0 for p in platforms(db)) for v in db["videos"] if v["readings"]]
    if len(allv) < 5:
        return print("Log 5+ videos for a forecast.")
    hit = sum(x >= VIDEO_TARGET for x in allv) / len(allv)
    mean, med = st.mean(allv), st.median(allv)
    print(f"All time: {hit:.0%} of videos reached {VIDEO_TARGET:,}. Median {med:,.0f}, mean {mean:,.0f} (the gap is your breakouts).")
    need = max(MONTH_TARGET - total, 0)
    print(f"At your current mean you need about {math.ceil(need / max(mean, 1)):,} more videos to reach the target. "
          f"With {left} days left that is {need / max(mean, 1) / max(left, 1):.1f} a day.")
    print("If that number is not realistic, raise the breakout rate (better topics) before raising the volume.")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="cmd", required=True)
    p = s.add_parser("init"); p.add_argument("lab"); p.add_argument("--brand", required=True)
    s.add_parser("labels")
    for name in ("add", "edit"):
        p = s.add_parser(name); p.add_argument("lab")
        if name == "edit":
            p.add_argument("id")
        p.add_argument("--title", required=name == "add")
        for t in list(TAGS) + FREE_TAGS:
            p.add_argument("--" + t)
        p.add_argument("--seconds", type=float); p.add_argument("--bridge-at", help="seconds, like 18-26")
        p.add_argument("--posted", help="date it went live, YYYY-MM-DD (add: today unless --planned)")
        p.add_argument("--script", help="path to the script file"); p.add_argument("--url", action="append", default=[])
        if name == "add":
            p.add_argument("--planned", action="store_true", help="written but not posted yet")
    p = s.add_parser("score"); p.add_argument("lab"); p.add_argument("id")
    p.add_argument("--platform", required=True, choices=["youtube", "instagram", "tiktok", "facebook"])
    p.add_argument("--hours", type=float, required=True, help="hours since posting")
    for m in METRICS:
        p.add_argument("--" + m.replace("_", "-"), type=float)
    p = s.add_parser("report"); p.add_argument("lab")
    p = s.add_parser("import"); p.add_argument("lab"); p.add_argument("file")
    p = s.add_parser("next"); p.add_argument("lab"); p.add_argument("--n", type=int, default=10)
    p = s.add_parser("pace"); p.add_argument("lab")
    p = s.add_parser("show"); p.add_argument("lab"); p.add_argument("id")
    x = a.parse_args()

    if x.cmd == "labels":
        for t, vals in TAGS.items():
            print(f"{t}: {', '.join(vals)}")
        return print(f"free text: {', '.join(FREE_TAGS)}")
    if x.cmd == "init":
        d = Path(x.lab).expanduser()
        (d / "scripts").mkdir(parents=True, exist_ok=True)
        f = d / "videos.json"
        if f.exists():
            return print(f"Lab already exists at {d}, left as it is.")
        if not (d / "playbook.md").exists():
            (d / "playbook.md").write_text(f"# {x.brand}: what we have learned\n\nDated lines: what the numbers showed, how sure we are, what changes next.\n", encoding="utf-8")
        store(f, {"brand": x.brand, "created": dt.date.today().isoformat(), "videos": []})
        return print(f"Lab ready at {d}")

    path, db = load(x.lab)
    if x.cmd in ("add", "edit"):
        tags = {t: getattr(x, t) for t in list(TAGS) + FREE_TAGS if getattr(x, t)}
        for t, val in tags.items():
            if t in TAGS and val not in TAGS[t]:
                print(f"note: '{val}' is a new {t} label. Known: {', '.join(TAGS[t])}")
        bridge = [float(b) for b in x.bridge_at.split("-")] if x.bridge_at else None
        if x.cmd == "add":
            posted = x.posted or (None if x.planned else dt.date.today().isoformat())
            v = {"id": f"V{len(db['videos']) + 1:03d}", "title": x.title, "posted": posted, "seconds": x.seconds,
                 "bridge_at": bridge, "script": x.script, "urls": x.url, "tags": tags, "readings": []}
            db["videos"].append(v)
        else:
            v = next((v for v in db["videos"] if v["id"].lower() == x.id.lower()), None)
            if not v:
                sys.exit(f"No video {x.id}.")
            v["tags"].update(tags)
            v["urls"] += [u for u in x.url if u not in v["urls"]]
            v.update({k: val for k, val in (("title", x.title), ("posted", x.posted), ("seconds", x.seconds),
                                            ("bridge_at", bridge), ("script", x.script)) if val is not None})
        store(path, db)
        return print(f"{'Added' if x.cmd == 'add' else 'Updated'} {v['id']}: {v['title']} ({'posted ' + v['posted'] if v['posted'] else 'planned'})")
    if x.cmd == "import":
        import_csv(db, x.file)
        return store(path, db)
    if x.cmd in ("score", "show"):
        v = next((v for v in db["videos"] if v["id"].lower() == x.id.lower()), None)
        if not v:
            sys.exit(f"No video {x.id}. Have: {', '.join(v['id'] for v in db['videos']) or 'none'}")
        if x.cmd == "score":
            r = {"platform": x.platform, "hours": x.hours, "read_on": dt.date.today().isoformat()}
            r.update({m: getattr(x, m) for m in METRICS if getattr(x, m) is not None})
            if r.get("views") is None:
                sys.exit("--views is required")
            v["readings"] = [q for q in v["readings"] if not (q["platform"] == r["platform"] and q["hours"] == r["hours"])] + [r]
            store(path, db)
            print(f"Saved {v['id']} {x.platform} at {x.hours:g}h")
        else:
            print(json.dumps(v, ensure_ascii=False, indent=1))
        _, normal = scored(db)
        for pf in platforms(db):
            r = latest(v, pf)
            if r:
                print(f"{pf}:")
                for line in diagnose(r, v, normal.get(pf)):
                    print("  - " + line)
        return
    {"report": lambda: report(db), "next": lambda: plan(db, x.n), "pace": lambda: pace(db)}[x.cmd]()


if __name__ == "__main__":
    main()
