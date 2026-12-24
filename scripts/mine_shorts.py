#!/usr/bin/env python3
"""Study real short videos: views, length, spoken words with timing.

Why this exists: "what goes viral" advice is mostly opinion. This compares a
channel's best shorts with the SAME channel's ordinary shorts, so channel size
cannot explain the difference.

  python mine_shorts.py channel @handle [@handle2 ...] --out DIR [--top 5] [--mid 5] [--alltime 0]
  python mine_shorts.py search "topic words" --out DIR [--n 8]
  python mine_shorts.py video URL [URL ...] --out DIR
  python mine_shorts.py survey @a @b @c ... --out DIR     # views + titles only, 1 page read per channel
  python mine_shorts.py captions DIR         # fill in missing transcripts later
  python mine_shorts.py cards DIR            # print readable cards from a saved DIR

Needs yt-dlp (pip install -U yt-dlp). Reads public pages only, no login, and
never downloads the video itself. Transcripts are for analysis: learn the
structure, never reuse another creator's lines.
"""
import argparse
import json
import re
import statistics as st
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

try:
    import yt_dlp
except ImportError:
    sys.exit("yt-dlp is missing. Run: python -m pip install -U yt-dlp")

FLAT = {"quiet": True, "no_warnings": True, "extract_flat": True, "skip_download": True}
# Stream lists and translated captions are not needed; skipping them halves the wait.
FULL = {"quiet": True, "no_warnings": True, "skip_download": True, "noplaylist": True,
        "ignore_no_formats_error": True, "logger": None,
        "extractor_args": {"youtube": {"skip": ["hls", "dash", "translated_subs"]}}}
UNITS = {"thousand": 1e3, "million": 1e6, "billion": 1e9, "k": 1e3, "m": 1e6, "b": 1e9}


class Quiet:
    def debug(self, m): pass
    info = warning = error = debug


FULL["logger"] = FLAT["logger"] = Quiet()


class Blocked(Exception):
    """YouTube asked for a human check. Stop and wait; do not work around it."""


blocked_hits = 0
captions_limited = False  # set on HTTP 429; the numbers still come through


def shorts_on_page(url):
    """One page read: every short shown on it, with its view count."""
    with yt_dlp.YoutubeDL({"quiet": True, "logger": Quiet()}) as y:
        html = y.urlopen(url).read().decode("utf-8", "replace")
    out, seen = [], set()
    for vid, label in re.findall(
            r'"shortsLockupViewModel":\{"entityId":"[^"]*?([\w-]{11})","accessibilityText":"((?:[^"\\]|\\.)*)"', html):
        label = json.loads(f'"{label}"')
        m = re.search(r"([\d.,]+)\s*(thousand|million|billion|[KMB])?\s+views?", label, re.I)
        if m and vid not in seen:
            seen.add(vid)
            out.append({"id": vid, "title": label[: m.start()].rstrip(", "),
                        "view_count": int(float(m.group(1).replace(",", "")) * UNITS.get((m.group(2) or "").lower(), 1))})
    cid = re.search(r'"externalId":"(UC[\w-]{22})"', html)
    return out, cid.group(1) if cid else None


def channel_page(handle):
    base = handle if handle.startswith("http") else "https://www.youtube.com/" + (handle if handle.startswith("@") else "@" + handle)
    return shorts_on_page(base.rstrip("/") + "/shorts")


def summarise(handle, settled):
    views = sorted((e["view_count"] for e in settled), reverse=True)
    total = sum(views) or 1
    return {
        "handle": handle, "scanned": len(views), "median_views": int(st.median(views)),
        "mean_views": int(total / len(views)), "best": views[0],
        "share_over_10k": round(sum(v >= 10000 for v in views) / len(views), 2),
        "top10pct_share_of_views": round(sum(views[:max(1, round(len(views) / 10))]) / total, 2),
    }


def survey(handles, workers=2):
    """Two page reads at a time. Sixteen at once got refused (HTTP 403) in testing, so stay slow."""
    refused = []

    def one(h):
        if len(refused) >= 3:
            print(f"NOT READ {h}: YouTube is refusing requests, rerun it later", file=sys.stderr)
            return None
        try:
            time.sleep(0.8)
            e, _ = channel_page(h)
            if len(e) < 12:
                raise RuntimeError(f"only {len(e)} shorts")
            return {"summary": summarise(h, e[5:]), "shorts": e[5:]}
        except Exception as err:
            if "403" in str(err) or "429" in str(err):
                refused.append(h)
            print(f"FAILED {h}: {str(err)[:120]}", file=sys.stderr)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return [r for r in pool.map(one, handles) if r]


def flat_list(url, limit):
    with yt_dlp.YoutubeDL({**FLAT, "playlistend": limit}) as y:
        info = y.extract_info(url, download=False)
    return info, [e for e in (info.get("entries") or []) if e]


def pick_caption(info):
    """Prefer human captions, then the auto captions in the spoken language."""
    lang = (info.get("language") or "").split("-")[0]
    human = info.get("subtitles") or {}
    auto = info.get("automatic_captions") or {}
    order = []
    for key in human:
        if key != "live_chat" and (not lang or key.split("-")[0] == lang):
            order.append((human[key], "human", key))
    for key in auto:
        if key.endswith("-orig"):
            order.append((auto[key], "auto", key))
    if lang and lang in auto:
        order.append((auto[lang], "auto", lang))
    if "en" in auto and not order:
        order.append((auto["en"], "auto", "en"))
    for formats, kind, key in order:
        for f in formats:
            if f.get("ext") == "json3":
                return f["url"], kind, key
    return None, None, None


def words_from_json3(raw):
    out = []
    for ev in raw.get("events", []):
        base = ev.get("tStartMs", 0)
        for seg in ev.get("segs") or []:
            text = seg.get("utf8", "").strip()
            if not text:
                continue
            t = (base + seg.get("tOffsetMs", 0)) / 1000
            pieces = text.split()
            span = (ev.get("dDurationMs", 0) / 1000) if len(ev.get("segs")) == 1 else 0
            for i, w in enumerate(pieces):
                out.append([round(t + (span * i / len(pieces) if span else 0), 2), w])
    return out


def fetch(video_id):
    global blocked_hits
    if blocked_hits >= 3:
        raise Blocked("stopped: YouTube is asking for human checks, try again in a few hours")
    try:
        return _fetch(video_id)
    except Exception as e:
        if "not a bot" in str(e):
            blocked_hits += 1
        raise


def fetch_all(ids, workers):
    """Returns {id: row}. A few at a time: quick for us, light for YouTube."""
    def one(i):
        try:
            return i, fetch(i)
        except Exception as e:
            print(f"  skip {i}: {str(e)[:120]}", file=sys.stderr)
            return i, None
    with ThreadPoolExecutor(max_workers=max(1, min(workers, 3))) as pool:
        return {i: r for i, r in pool.map(one, ids) if r}


def add_captions(y, info, row):
    global captions_limited
    cap_url, kind, key = pick_caption(info)
    if not cap_url:
        row["caption_error"] = "none published"
        return
    if captions_limited:
        row["caption_error"] = "rate limited, run: captions DIR later"
        return
    try:
        row["words"] = words_from_json3(json.loads(y.urlopen(cap_url).read().decode("utf-8")))
        row["caption_kind"], row["caption_lang"] = kind, key
        row.pop("caption_error", None)
    except Exception as e:
        if "429" in str(e):
            captions_limited = True
        row["caption_error"] = str(e)[:160]


def fill_captions(folder, workers):
    """Retry only the videos whose transcript is missing."""
    for p in sorted(Path(folder).glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        todo = [r for r in d.get("videos", []) if not r.get("words") and r.get("caption_error") != "none published"]
        if not todo:
            continue
        got = fetch_all([r["id"] for r in todo], workers)
        for r in d["videos"]:
            if got.get(r["id"], {}).get("words"):
                r.update({k: v for k, v in got[r["id"]].items()})
                r.pop("caption_error", None)
        p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{p.name}: {sum(bool(r.get('words')) for r in d['videos'])}/{len(d['videos'])} have transcripts", flush=True)
        if captions_limited:
            return print("YouTube is still limiting captions. Try again in an hour or more.")


def _fetch(video_id):
    url = video_id if video_id.startswith("http") else f"https://www.youtube.com/watch?v={video_id}"
    with yt_dlp.YoutubeDL(FULL) as y:
        info = y.extract_info(url, download=False)
        row = {
            "id": info.get("id"),
            "url": info.get("webpage_url") or url,
            "title": info.get("title"),
            "channel": info.get("channel") or info.get("uploader"),
            "subs": info.get("channel_follower_count"),
            "views": info.get("view_count"),
            "likes": info.get("like_count"),
            "comments": info.get("comment_count"),
            "duration": info.get("duration"),
            "date": info.get("upload_date"),
            "description": (info.get("description") or "")[:600],
            "hashtags": re.findall(r"#\w+", (info.get("title") or "") + " " + (info.get("description") or "")),
            "words": [],
        }
        add_captions(y, info, row)
    row.update(measure(row))
    return row


def measure(row):
    w = [x for x in row["words"] if not re.fullmatch(r"\[.*\]|\(.*\)|[♪>]+", x[1])]
    if len(w) < 8:
        return {"n_words": len(w)}
    dur = row.get("duration") or w[-1][0] or 1
    spoken = max(w[-1][0] - w[0][0], 1)
    text = " ".join(x[1] for x in w)

    def upto(sec):
        return " ".join(x[1] for x in w if x[0] < sec)

    return {
        "n_words": len(w),
        "first_word_at": w[0][0],
        "wps": round(len(w) / spoken, 2),
        "words_first_3s": len(upto(3).split()),
        "first_3s": upto(3),
        "first_6s": upto(6),
        "last_6s": " ".join(x[1] for x in w if x[0] > dur - 6),
        "opens_with_question": "?" in upto(6) or bool(
            re.match(r"(?i)(why|how|what|who|where|when|which|did|do|does|is|are|can|could|would|have|has|should)\b", text)),
        "opens_with_you": bool(re.search(r"(?i)\b(you|your|you're)\b", upto(3))),
        "number_in_first_6s": bool(re.search(r"\d|\b(one|two|three|four|five|six|seven|eight|nine|ten|hundred|thousand|million|billion)\b", upto(6), re.I)),
        "but_so_per_100w": round(100 * len(re.findall(r"(?i)\b(but|so|because|until|then|except|instead)\b", text)) / len(w), 1),
        "you_per_100w": round(100 * len(re.findall(r"(?i)\b(you|your|you're|yourself)\b", text)) / len(w), 1),
        "avg_word_len": round(sum(len(re.sub(r"\W", "", x[1])) for x in w) / len(w), 2),
        "cta": sorted(set(m.lower() for m in re.findall(
            r"(?i)\b(subscribe|follow|link in|comment|download|sign up|check out|try it|bio|website|app)\b", text))),
    }


def channel(handle, top, mid, alltime, workers):
    entries, cid = channel_page(handle)
    if len(entries) < 12:
        raise RuntimeError(f"only {len(entries)} shorts found (check the handle, or the channel posts few shorts)")
    # The newest few are still collecting views, so they would look like flops.
    settled = entries[5:]
    med = st.median(e["view_count"] for e in settled) or 1
    ranked = sorted(settled, key=lambda e: -e["view_count"])
    winners = ranked[:top]
    rest = ranked[top:]
    m = len(rest) // 2
    ordinary = rest[max(m - mid // 2, 0): max(m - mid // 2, 0) + mid]
    summary = summarise(handle, settled)
    tiers = {e["id"]: "winner" for e in winners} | {e["id"]: "ordinary" for e in ordinary}
    if alltime and cid:
        _, best = flat_list("https://www.youtube.com/playlist?list=UUPS" + cid[2:], alltime)
        for e in best[:alltime]:
            tiers.setdefault(e["id"], "alltime")
    listed = {e["id"]: e["view_count"] for e in settled}
    rows = []
    for vid, r in fetch_all(list(tiers), workers).items():
        r["tier"] = tiers[vid]
        r["x_median"] = round((r["views"] or listed.get(vid, 0)) / med, 2)
        rows.append(r)
    summary["fetched"], summary["wanted"] = len(rows), len(tiers)
    return summary, rows


def save(out, name, payload):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    p = out / (re.sub(r"\W+", "_", name).strip("_")[:60] + ".json")
    p.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    return p


def timed_text(row, step=5):
    if not row.get("words"):
        return f"  (no transcript: {row.get('caption_error') or 'no speech'})"
    buckets = {}
    for t, w in row["words"]:
        buckets.setdefault(int(t // step) * step, []).append(w)
    return "\n".join(f"  [{b:>3}s] {' '.join(ws)}" for b, ws in sorted(buckets.items()))


def cards(folder):
    for p in sorted(Path(folder).glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        if "videos" not in d:
            continue
        s = d.get("summary") or {}
        print(f"\n===== {p.stem} {json.dumps(s, ensure_ascii=False)}")
        for r in d["videos"]:
            bits = [r.get("tier", "found") + (f" x{r['x_median']} of channel normal" if r.get("x_median") else ""),
                    f"{r['views'] or 0:,} views"]
            if r.get("subs"):  # far more views than subscribers means the idea travelled, not the audience
                bits.append(f"{r['subs']:,} subs ({(r['views'] or 0) / r['subs']:.1f} views per sub)")
            if r.get("duration"):
                bits.append(f"{r['duration']}s")
            if r.get("wps"):
                bits.append(f"{r['n_words']} words, {r['wps']}/s")
            print("\n--- " + " | ".join(bits) + f" | {r['title']} | {r['url']}")
            print(timed_text(r))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="cmd", required=True)
    c = s.add_parser("channel"); c.add_argument("handles", nargs="+"); c.add_argument("--out", required=True)
    c.add_argument("--top", type=int, default=5); c.add_argument("--mid", type=int, default=5)
    c.add_argument("--alltime", type=int, default=0, help="also fetch the N most popular shorts ever")
    for sp in (c,): sp.add_argument("--workers", type=int, default=3)
    q = s.add_parser("search"); q.add_argument("query"); q.add_argument("--out", required=True)
    q.add_argument("--n", type=int, default=8); q.set_defaults(workers=3)
    v = s.add_parser("video"); v.add_argument("urls", nargs="+"); v.add_argument("--out", required=True)
    k = s.add_parser("cards"); k.add_argument("folder")
    u = s.add_parser("survey"); u.add_argument("handles", nargs="+"); u.add_argument("--out", required=True)
    f = s.add_parser("captions"); f.add_argument("folder"); f.add_argument("--workers", type=int, default=2)
    x = a.parse_args()

    if x.cmd == "cards":
        return cards(x.folder)
    if x.cmd == "captions":
        return fill_captions(x.folder, x.workers)
    if x.cmd == "survey":
        data = survey(x.handles)
        p = save(x.out, "survey_" + time.strftime("%Y%m%d_%H%M%S"), {"channels": data})
        for c in sorted(data, key=lambda c: -c["summary"]["median_views"]):
            print(json.dumps(c["summary"], ensure_ascii=False))
        return print(f"{len(data)} channels, {sum(len(c['shorts']) for c in data)} shorts -> {p}")
    if x.cmd == "channel":
        for h in x.handles:
            try:
                summary, rows = channel(h, x.top, x.mid, x.alltime, x.workers)
            except Exception as e:
                print(f"FAILED {h}: {str(e)[:200]}", file=sys.stderr)
                continue
            p = save(x.out, h, {"summary": summary, "videos": rows})
            print(f"{h}: {json.dumps(summary, ensure_ascii=False)} -> {p.name}", flush=True)
        return
    if x.cmd == "search":
        from urllib.parse import quote_plus
        base = "https://www.youtube.com/results?search_query="
        found = {}
        for q_text in (x.query, x.query + " #shorts"):
            for e in shorts_on_page(base + quote_plus(q_text))[0]:
                found[e["id"]] = e
        entries = sorted(found.values(), key=lambda e: -e["view_count"])
        ids, name = [e["id"] for e in entries[: x.n]], "search_" + x.query
    else:
        ids, name = x.urls, "videos_" + time.strftime("%Y%m%d_%H%M%S")
    if not ids:
        return print("Nothing found. Try other words a viewer would type, or skip this and use channel @name on a rival.")
    rows = list(fetch_all(ids, 3).values())
    p = save(x.out, name, {"summary": {"source": x.cmd, "found": len(rows)}, "videos": rows})
    print(f"{len(rows)} videos -> {p}")


if __name__ == "__main__":
    main()
