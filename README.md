# Shorts God Mode

A Claude skill that writes scripts for YouTube Shorts, Instagram Reels and TikTok. It reads your product's website, looks at Shorts that already won, and writes scripts that tell a story and sell without sounding like an ad. After you post, it learns from your numbers.

## What you get for each video

- a voiceover you can read or paste into a voice tool
- a shot list with the text for the screen
- other openings to test
- a caption, hashtags and a pinned comment

A checker reads every script for lines that are too fast to say, answers given away too early, and claims that need proof.

## Install

Clone it into your Claude skills folder:

```
git clone https://github.com/YOUR-NAME/shorts-god-mode.git ~/.claude/skills/shorts-god-mode
```

Then start a new Claude Code session.

You need Python 3 (tested with 3.11). To look up winning Shorts on YouTube, also install yt-dlp:

```
pip install -U yt-dlp
```

## Use it

Ask in plain words:

- "make me a short for mysite.com"
- "give me 10 TikTok ideas for my app"
- "fix this script"
- "why are my shorts not getting views?"

About three days after posting, send it the views, how many stayed to watch, the average time watched, and the clicks or sales. It saves them in `~/ShortsLab/<brand>` and plans the next batch from what worked. When a style keeps failing, it tells you to change it.

## What's inside

| Path | What it does |
|---|---|
| `SKILL.md` | the steps Claude follows |
| `references/` | hooks, structures, product bridges, captions, platform rules, learning from results |
| `scripts/check_script.py` | checks timing, claims and early answers |
| `scripts/lab.py` | saves results and suggests what to try next |
| `scripts/mine_shorts.py` | reads public YouTube pages to study winning Shorts |

## Good to know

It can't promise views or sales. It won't write fake reviews, made-up income claims, or scripts that hide who owns the product. YouTube sometimes blocks transcript requests, and then it works from titles, views and video lengths.
