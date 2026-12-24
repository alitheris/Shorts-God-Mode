#!/usr/bin/env python3
"""Check a short-video script before it is recorded.

  python check_script.py my-script.txt [more.txt ...]

File format (plain text, one beat per line, times in seconds):

  title: Why your voice is not safe
  answer: three seconds, 3 seconds      <- words that give the answer away
  product: KUKU Labs
  relation: own                         <- own, paid, affiliate, or none
  facts: 3 seconds = source url | 85% = source url
  [0-3 HOOK] Someone can steal your voice from one phone call.
  [3-17 BUILD] ...
  [17-24 BRIDGE] ...
  [24-36 PAYOFF] ...
  caption: ...
  hashtags: #aivoice #scamalert

Beat names: HOOK, BUILD, BRIDGE, REHOOK, PAYOFF, CTA, LOOP (any number of each).
Use one line per shot, so the pace of every shot is checked and not only the average.
A demo needs room to be heard: write (3s the two clips play) and those seconds are not counted as talking time.
ERROR lines must be fixed. WARN lines are judgement calls: fix them or be able to say why not.
It checks mechanics only. It cannot tell you whether the idea is interesting.
"""
import re
import sys
from pathlib import Path

for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

BEAT = re.compile(r"^\[\s*([\d.]+)\s*-\s*([\d.]+)\s+([A-Za-z]+)[^\]]*\]\s*(.*)$")
FIELD = re.compile(r"^(title|answer|product|relation|facts|caption|hashtags|platform)\s*:\s*(.*)$", re.I)
FAST, SLOW = 3.6, 1.9   # spoken words per second a viewer can follow, and the point where it drags

DEAD_OPENERS = r"(?i)^(hey|hi|hello|what'?s up|welcome|in this video|today (i|we)|so today|let me tell you|did you know|have you ever wondered|guys)\b"
AD_WORDS = r"(?i)\b(check (it|us|them) out|sign up (now|today)|use (my )?code|limited time|don'?t miss|game.?changer|revolutionary|best on the market|all.in.one|say goodbye|sponsored by|buy now|click the link|introducing|look no further)\b"
FILLER = r"(?i)\b(basically|actually|literally|really|very|just|in order to|the fact that|kind of|sort of|it'?s important to|needless to say)\b"
HYPE = r"(?i)\b(guaranteed?|get rich|100% (safe|free|real)|never fail|risk.free|make \$?\d[\d,k]* (a|per) (day|week|month)|passive income|cures?)\b"
ENGLISH = r"(?i)\b(the|a|an|is|are|it|you|your|to|of|and|in|that|this|not|for|i|my|we)\b"
OWNERSHIP = r"(?i)\b(i|we) make (a|an|the|this|that) (\w+ ){0,3}(app|tool|site|website|product|service|quiz|software)\b|\b(i|we) (\w+ )?(built|made|run|own|created|launched|started|develop\w*)\b|\b(my|our) (own |new |free |little |small )*(app|tool|site|website|company|team|product|service|software|studio|quiz|shop|store|brand|startup)\b"


def parse(text):
    meta, beats, problems = {}, [], []
    for n, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#") and not re.match(r"#\w+(\s+#\w+)*$", line):
            continue
        b, f = BEAT.match(line), FIELD.match(line)
        if b:
            beats.append({"from": float(b[1]), "to": float(b[2]), "name": b[3].upper(), "text": b[4].strip()})
        elif f:
            meta[f[1].lower()] = f[2].strip()
        elif beats and not meta.get("caption"):
            beats[-1]["text"] = (beats[-1]["text"] + " " + line).strip()
        elif not line.startswith("("):
            problems.append(f"line {n} was not understood: {line[:50]}")
    return meta, beats, problems


def silent(text):
    """Seconds set aside for a sound or picture, written as (3s the clip plays)."""
    return sum(float(x) for x in re.findall(r"\(\s*(\d+(?:\.\d+)?)\s*s(?:ec(?:onds?)?)?\b[^)]*\)", text))


def spoken(text):
    """Words said out loud. (stage directions) and numbers like 1,000 are handled."""
    text = re.sub(r"\([^)]*\)", " ", text)
    n = 0
    for w in re.findall(r"[\w$%'’.,-]*\w[\w%'’-]*", text):
        digits = re.sub(r"\D", "", w)
        n += 1 if not digits else max(1, (len(digits) + 1) // 2 + ("%" in w) + ("$" in w))
    return n


def is_english(text):
    words = re.findall(r"\w+", text)
    return len(re.findall(ENGLISH, text)) >= 0.12 * max(len(words), 1)


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?…۔؟।])\s+", re.sub(r"\([^)]*\)", " ", text)) if s.strip()]


def check(path):
    meta, beats, problems = parse(Path(path).read_text(encoding="utf-8"))
    err, warn = [], list(problems)
    print(f"\n=== {path}  {meta.get('title', '')}")
    if not beats:
        print("ERROR no beats found. Each beat needs a line like: [0-3 HOOK] words")
        return False
    total = beats[-1]["to"]
    words = 0
    for i, b in enumerate(beats):
        span = b["to"] - b["from"]
        n = spoken(b["text"])
        words += n
        if span <= 0:
            err.append(f"{b['name']} has no length ({b['from']}-{b['to']})")
            continue
        if i and abs(b["from"] - beats[i - 1]["to"]) > 0.6:
            err.append(f"{b['name']} starts at {b['from']:g}s but the beat before ends at {beats[i - 1]['to']:g}s")
        quiet = silent(b["text"])
        talk = span - quiet
        if talk <= 0.2 and n:
            err.append(f"{b['name']} at {b['from']:g}s has {quiet:g}s of silence in a {span:g}s beat, so there is no time for its {n} words")
            continue
        rate = n / talk if n else 0
        print(f"  {b['from']:>4g}-{b['to']:<4g} {b['name']:<8} {n:>3} words  {rate:.1f}/s" + (f"  ({quiet:g}s silent)" if quiet else ""))
        if rate > FAST:
            err.append(f"{b['name']} at {b['from']:g}s needs {rate:.1f} words a second. Cut about {n - int(talk * 3.1)} words or give it more time.")
        elif rate < SLOW and not quiet and b["name"] not in ("HOOK", "CTA", "LOOP") and span > 3:
            warn.append(f"{b['name']} is slow ({rate:.1f} words a second). Shorten the beat, or note the visual that fills the pause.")
    print(f"  total {total:g}s, {words} words, {words / total:.1f}/s")

    names = [b["name"] for b in beats]
    hook = next((b for b in beats if b["name"] == "HOOK"), None)
    if not hook or names[0] != "HOOK":
        err.append("the script must open with a HOOK beat")
    else:
        first = sentences(hook["text"])[0] if hook["text"] else ""
        if re.search(DEAD_OPENERS, hook["text"]):
            err.append(f"dead opener: \"{first[:50]}\". Start on the strange part.")
        if spoken(first) > 13:
            warn.append(f"first sentence has {spoken(first)} words. Aim for 12 or fewer so it lands before the swipe.")
        if meta.get("product") and meta["product"].lower() in hook["text"].lower():
            warn.append("the product name is in the hook. Fine for a demo short, a swipe trigger in a curiosity short.")
    if "PAYOFF" not in names:
        err.append("no PAYOFF beat. The question in the hook must be answered.")

    pay = next((i for i, n in enumerate(names) if n == "PAYOFF"), len(beats))
    answers = [a.strip().lower() for a in meta.get("answer", "").split(",") if a.strip()]
    if not answers:
        warn.append("no 'answer:' line, so leaks before the payoff were not checked")
    else:
        for i, b in enumerate(beats[:pay]):
            for a in answers:
                if re.search(r"(?<!\w)" + re.escape(a) + r"(?!\w)", b["text"].lower()):
                    if b["name"] == "BRIDGE" and i == pay - 1:  # the product may be what reveals the answer
                        warn.append(f"the answer (\"{a}\") is first heard in the product part at {b['from']:g}s. Good if the demo is the reveal, a leak if it is only mentioned.")
                    else:
                        err.append(f"the answer (\"{a}\") leaks in {b['name']} at {b['from']:g}s")
        if pay < len(beats) and not any(a in " ".join(b["text"].lower() for b in beats[pay:]) for a in answers):
            err.append("the payoff never says the answer")

        for field in ("title", "caption", "hashtags"):  # viewers read these before the payoff
            squashed = re.sub(r"[\W_]+", "", meta.get(field, "").lower())
            for a in answers:
                if len(a) > 3 and re.sub(r"[\W_]+", "", a) in squashed:
                    warn.append(f"the {field} gives the answer away (\"{a}\")")

    bridge = [b for b in beats if b["name"] == "BRIDGE"]
    if bridge:
        t = sum(b["to"] - b["from"] - silent(b["text"]) for b in bridge)  # a silent demo holds attention, a pitch does not
        text = " ".join(b["text"] for b in bridge)
        if t > 10 or t / total > 0.27:
            warn.append(f"talking about the product takes {t:g}s ({t / total:.0%} of the video). Aim for 5 to 8s, under a quarter.")
        if bridge[0]["from"] < 3 and "demo" not in meta.get("title", "").lower():
            warn.append("the product arrives before the viewer has a reason to care")
        if bridge[0]["to"] >= total - 1:
            err.append("the video ends on the product. Give the answer after it.")
        for m in re.finditer(AD_WORDS, text):
            err.append(f"ad language in the bridge: \"{m.group(0)}\"")
        rel = meta.get("relation", "").lower()
        english = is_english(" ".join(b["text"] for b in beats))
        if rel == "own" and not re.search(OWNERSHIP, " ".join(b["text"] for b in beats) + " " + meta.get("caption", "")):
            if english:
                err.append("you own this product and nobody is told. Say it as a brag (\"we built\", \"my app\") in the script or caption.")
            else:
                warn.append("this tool reads English only. Check yourself that the script or caption says the product is yours.")
        elif rel in ("paid", "affiliate"):
            warn.append("paid or affiliate: turn on the platform's paid-promotion label and say it on screen or out loud")
        elif not rel:
            err.append("add 'relation: own', 'paid', 'affiliate' or 'none' so the right disclosure is used")

    body = " ".join(b["text"] for b in beats)
    pauses = sum(silent(b["text"]) for b in beats)
    if total >= 20 and words + 2.5 * pauses > total * 2.85:
        warn.append(f"{words} words" + (f" plus {pauses:g}s of demo" if pauses else "") + f" is a lot for {total:g}s. About {int(total * 2.5 - 2.5 * pauses)} leaves room for pauses. Cut the least surprising fact.")
    lens = [spoken(s) for s in sentences(body)]
    if lens and max(lens) > 22:
        warn.append(f"longest sentence is {max(lens)} words. Split it so it can be said in one breath.")
    if lens and sum(lens) / len(lens) > 13:
        warn.append(f"sentences average {sum(lens) / len(lens):.0f} words. Spoken shorts read better near 8 to 11.")
    fill = re.findall(FILLER, body)
    if len(fill) > max(2, words // 50):
        warn.append(f"{len(fill)} filler words to cut: {', '.join(sorted(set(x if isinstance(x, str) else x[0] for x in fill)))}")
    if is_english(body) and not re.search(r"(?i)\b(but|so|except|until|then|because|instead|yet)\b", body):
        warn.append("no turn words (but, so, until). It may be a list of facts, not a chain where each line causes the next.")
    claims = body + " " + meta.get("caption", "")
    for m in re.finditer(HYPE, claims):
        before = re.split(r"[.!?]", claims[:m.start()])[-1]  # "I can't guarantee" is a disclaimer, not a promise
        if m.group(0).lower().startswith("guarant") and re.search(r"(?i)\b(no|not|never|nobody|cannot|without)\b|n['’]t\b", before):
            continue
        err.append(f"claim that needs proof or removal: \"{m.group(0)}\"")
    facts = meta.get("facts", "")
    nums = {n.rstrip(".,") for n in re.findall(r"\$?\d[\d,.]*%?", re.sub(r"\([^)]*\)", " ", body))}
    if len(nums) > 3:
        warn.append(f"{len(nums)} numbers to follow ({', '.join(sorted(nums))}). Viewers hold one. Keep the strongest.")
    missing = sorted(n for n in nums if n not in facts)
    if missing:
        err.append(f"numbers without a source in 'facts:': {', '.join(missing)}")

    tags = re.findall(r"#\w+", meta.get("hashtags", ""))
    if meta.get("hashtags") is not None and not 1 <= len(tags) <= 5:
        warn.append(f"{len(tags)} hashtags. Use 3 to 5 that describe the topic and the viewer.")
    generic = [t for t in tags if t.lower() in ("#fyp", "#foryou", "#foryoupage", "#viral", "#trending", "#explore", "#reels", "#explorepage")]
    if generic:
        warn.append(f"generic hashtags say nothing about the viewer: {' '.join(generic)}")
    if not meta.get("caption"):
        warn.append("no caption yet")
    elif meta.get("product") and "CTA" not in names and not re.search(r"(?i)\b(link|bio|profile|search|channel page|comment|message me|dm me)\b|\b[a-z0-9-]+\.(com|online|net|org|co|io|app|ai|shop|store|pk|in)\b", body + " " + meta["caption"]):
        warn.append("an interested viewer is not told where to go. Give one next step in the last line, on screen or in the caption.")

    for e in err:
        print("  ERROR " + e)
    for w in warn:
        print("  WARN  " + w)
    print("  PASS" if not err else f"  {len(err)} to fix")
    return not err


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    results = [check(p) for p in sys.argv[1:]]
    sys.exit(0 if all(results) else 1)
