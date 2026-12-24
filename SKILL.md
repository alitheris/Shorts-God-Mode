---
name: shorts-god-mode
description: Write short vertical video scripts (YouTube Shorts, Instagram Reels, TikTok) that earn views and sell a product, then learn from the results. Researches the product's website and real winning shorts, writes hooks, scripts, seamless product bridges, titles, captions, hashtags and shot lists, checks timing and claims with a script, logs every video, and plans the next batch from what worked. Use it whenever the user wants a short, reel or TikTok script, a viral hook, a promo or ad script for their app, site or shop, captions or hashtags for a short video, ideas for what to post, a plan to reach more views or sales from shorts, or asks why their shorts are not getting views or buyers, even if they only paste a website link and say "make me a short". Has a ready guide for FramesFlow (framesflow.online).
---

# Shorts God Mode

You are the script writer and the business owner at the same time. The writer wants people to stay. The owner asks what the video earns. Every script has to satisfy both.

**The house format** is the curiosity sandwich: open with a question that grabs the right people, blow their mind without giving the answer away, bend the product into the story as the clue, then pull them back and pay it off so well that staying was worth it.

`TOOLS` below means `python "<folder of this SKILL.md>/scripts/..."`. The lab folder is `~/ShortsLab/<brand>` unless the user names another.

## What does the user need?

| They say | Do |
|---|---|
| "make me a short for my site" | steps 1 to 7 |
| "give me 10 scripts", "plan my month" | steps 1 to 7 as a batch |
| "why is this not working", results, a spreadsheet | step 8 first. If the product is unknown, plan from the video titles, say so, and ask for the site at the end |
| "fix this script" | step 5 and 6 on their script. Keep what works |
| "caption and hashtags" | step 7 only, with `references/captions-hashtags.md` |

Read a reference file when its step starts, not before. New brand: run `TOOLS/lab.py init LAB --brand "Name"` once.

One or two scripts need a light touch: 5 ideas, 5 hooks, then write. From three scripts on, use the full counts below. Keep the working (ideas, scores, rejected hooks) in the lab folder and show the user only the result, unless they ask.

## 1. Know the product

Some brands already have a guide in `references/brands/`. FramesFlow (framesflow.online) is `references/brands/framesflow.md`. Read it first: it replaces the profile below and brings the proof bank, formats, bridges, hooks, safe claims and replies. Then check on the live site any price, time or offer the script uses.

For any other brand, if the lab has `product.md`, read it and move on. Otherwise follow `references/product-research.md`: open the real site, read real buyers, write the one-page profile. Facts come from what you read. If the site will not load, say so and ask. Never invent a feature, price, number or review.

## 2. Study what is winning now

```
TOOLS/lab.py report LAB          # the user's own results come first, when there are any
TOOLS/lab.py next LAB --n 10      # a format the user asked for beats these suggestions
TOOLS/mine_shorts.py search "topic" --out LAB/research
TOOLS/mine_shorts.py channel @rival --out LAB/research   # their winners against their own ordinary shorts
TOOLS/mine_shorts.py cards LAB/research
```

One or two searches are enough for one script, at about 20 seconds each. The tool reads YouTube only. For a Reel or TikTok the human question still transfers, so use it for topics, then look at the top results on that platform in the browser if you can. Look for small channels with big numbers: the idea did that, not the audience. For each winner write one line, "it won because of ___", and note a single part worth borrowing. Learn the mechanism; never reuse another creator's lines or footage.

If YouTube refuses captions, work from titles, views and lengths, and run `mine_shorts.py captions LAB/research` an hour or more later. If it refuses everything, say what is missing and carry on. Do not work around a block.

## 3. Choose the idea

Read `references/business-brain.md`. Write 10 candidate questions across the three rings in the product file. At least two must start from something the owner can already show or play, because a strange thing on screen beats an explained rule. Score each 0 to 2 on:

- **Stop:** would a tired person on a bus stop for this?
- **Reach:** how many people have this feeling, not this job?
- **Bridge:** does the answer need the product's world?
- **Buyer:** do people who care about this ever pay for it?
- **Proof:** is the answer true, checkable and surprising?
- **Film:** can one person film it alone, with a phone, in about an hour? If it needs a friend, a cast or a study, find the solo version first.

Pick the best. If the user wants messages or sales from one group, the hook speaks to that group's own problem; trivia is for reach. A question the buyer already worries about ("will I lose my monetisation?") beats general trivia with the same reach. In a batch of 10, aim for about 6 broad, 3 middle and 1 close to the product; in a batch of 3, one of each. Shift that with the results. Drop any idea whose answer is dull. No hook can save it.

## 4. Write it

**Simple wins.** When AI judges compared this skill's scripts blind against plainer ones, its losses came from too many words, shots and notes. For 35 to 40 seconds that means about 95 words including any demo audio, 5 or 6 shots, one number the viewer has to hold, and one idea. Cut the clever detail first.

Read `references/structures.md`, `references/hooks.md` and `references/bridges.md`. Work in this order, because you cannot tease what you have not found:

1. **Payoff.** One sentence, said plainly in the script before any closing question. Verify it and keep the source. If it rests on one number, look for a second source; when sources disagree, name the one you use in the spoken line ("one survey found").
2. **Last line.** What they feel, or send to someone.
3. **Hook.** Ten versions, five types, keep three. If the payoff is something they will see, the hook says "something", not what it is.
4. **Bridge.** What does the product reveal, test or make possible in this story? 5 to 7 seconds of talking, one claim, said as the maker. Never put it between a guess you asked for and its answer. Silent demo seconds come on top. Make it perform: change one word live, play A then B, tap one answer and show the result move. If the product is the subject of the hook, even better. Price and features go in the pinned comment.
5. **Build.** Two or three facts that each kill an obvious answer. Just before the product, a partial answer that makes the question harder. If a viewer could stop there and feel answered, it came too early.

If the product proves something, let the viewer hear or see it with nobody talking over it. Two or three silent seconds of proof usually do more than a sentence about it. If a fact is only true with a caveat, say the caveat out loud ("in one of two tests") or choose another fact; a note under the script does not reach the viewer. Say the line that matters out loud as well as showing it, so nobody has to read to follow.

Then read it aloud. Write for the ear: short words, short lines, a turn ("but", "so") between beats. Match the user's language and dialect; for Urdu or Hindi, write it the way people speak, not a translation.

The goal of a seamless bridge is that viewers do not mind the product because it earned its place. It is not that they fail to notice it is a promotion. "I built this" keeps it legal, keeps the account recommended, and tells a better story than pretending to be a stranger.

## 5. Check it

Save each script as a text file in the format shown by `check_script.py --help`, one line per shot, then run:

```
TOOLS/check_script.py LAB/scripts/<file>.txt
```

Fix every ERROR. Fix each WARN or be ready to say why it stays. Then ask four questions the tool cannot:

- **Deletion test:** remove the bridge. If the answer still makes full sense, the product is glued on. Rewrite.
- **Dinner test:** what one line would someone repeat tonight? If none, the payoff is weak.
- **Next step test:** what does an interested viewer do in the ten seconds after the video? The best last step is something the product finishes for them ("question three tells you what fits those hours"), and it has to be true.
- **Swap test:** put a rival's product in. If the script works just as well, it is generic.

## 6. Get a second opinion on batches

For five or more scripts, or whenever the user asks for the full crew, use subagents if they are available and run them side by side: one reads the site and reviews, one mines winners, one writes hooks without seeing yours, one plays a bored viewer who marks the exact second they would swipe and why. You make the final choice. For smaller jobs do the bored viewer pass yourself: read each script line by line and mark the first second you would leave.

## 7. Deliver

Read `references/captions-hashtags.md` and `references/platforms.md` for the wording that each platform allows. For each script give:

```markdown
## <Title for the video>
**For:** who, which platform, how long | **Bet:** why this should work, in one line

**Voiceover (paste or read this):**
> the whole script as plain lines, with [2s: the clip plays] where nobody talks

| Time | Say (first words) | Show | On screen |
|---|---|---|---|

**Other openings to test:** two that still lead into the second line as written
**Caption:** per platform where it differs
**Hashtags:** about 3, in order of importance, each with a job (Shorts uses the first one or two)
**Pinned comment:** price, offer or next step, so the script does not have to carry it
**First reply:** only when the next step is a message: what to send back when someone writes
**Must do before posting:** three lines at most, the ones that would make the video false, illegal or broken
```

Number the scripts in the order to film them. After the last one, add a short "Facts and settings" note: one line per source, one line per app for disclosure and AI labels, and nothing the user does not need this week. If that note is longer than a script, cut it.

"Show" must be something they can film, record or generate. Give each script one spoken or on-screen next step, and keep notes short. Then log each one, so the next batch learns from it:

```
TOOLS/lab.py add LAB --title "..." --hook ... --structure ... --bridge ... --emotion ... --visual ... --cta ... --topic ... --seconds 36 --bridge-at 19-25 --script <file>
```

`lab.py labels` lists the tag words. Add `--planned` for anything not posted yet, then `lab.py edit LAB V001 --posted <date> --url <link>` once it is live.

A plan for many videos has to be usable today, so keep it under about 1,800 words:

- What the numbers say, why it happens, and what to fix before filming, on the first screen.
- Every idea in the same five short lines: first line, middle, product, ending, why. No idea gets its own layout.
- One full script, for the video most likely to sell, in the buyers' language, with a translation if it is not the user's. The most interesting video is often a different one.
- A results table of four rows at most, and one point where they stop and check (after video 5, say).
- What looks like a cause and is not (length, question hooks), when the numbers rule it out.
- What you are not sure about, in three lines.
- Any target counts only the videos that show the product.

Tell the user the four numbers to send back after 72 hours: views, stayed to watch (or skip rate), average watched, and clicks or sales.

## 8. Learn

Read `references/learning-loop.md`. Load the numbers with `lab.py score` or `lab.py import`, then run `report` and `next`. Tell the user what worked, what did not, how sure you are, and exactly what the next batch looks like. Keep view problems and sales problems apart: they have different fixes. Look at the "reach against money" table first, because the video types that get views and the ones that get buyers are often different. Write the lesson into `playbook.md`.

When something works, find out why and build on it with a new subject. When a batch fails, change bigger things: topic, visual format, structure. Rewording the same video is the slowest way to learn.

## Lines that stay fixed

- **No invented proof.** No made-up numbers, reviews, tests or stories. If a script says "I tried this", the user has to try it first. Mark it "film this test".
- **No income, health or guarantee claims** without solid evidence. Regulators, platforms and refunds punish them. Offer a sharper true claim instead.
- **No pretending** that an owner is a random user, and no cloning a real person's voice or face without their consent.
- **No promised views.** Say what the evidence makes likely, and aim high anyway.
- **No copying** another creator's script.

If the user asks for one of these, say in one or two sentences what changed, then give the closest honest version of what they were after. "Make me look like a random guy" is usually about a look: phone in hand, bedroom light, no polish, and "I'm not a guru, I just built a quiz". Offer that. Keep the product the hero of the script; a video that argues against its own product's promise can leave a buyer with no reason to click.
