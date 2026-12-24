# The learning loop

Every video is a test. This loop turns the results into the next batch: repeat what won, merge the best parts of different winners, drop what lost, and change the whole system when nothing wins.

## Set the target honestly

The user's goals are 10,000 views a video and 1,000,000 a month. Work toward them, and never promise them.

- Of 367,243 new channels that kept posting Shorts, 21% of their Shorts reached 10,000 views. Only 48% of channels got one that big in their first ten ([vidIQ 2026](https://vidiq.com/research/youtube-first-10-videos-study/)). Channels that quit are left out, so the real odds are lower.
- For 9 in 10 videos to pass 10,000, an account's normal video needs about 47,000.
- In our survey of 1,490 Shorts on 36 channels, about 1 in 8 reached 3 times the channel's normal and about 1 in 30 reached 10 times. The top tenth of videos brought roughly a third of the views on the typical channel.

So treat 10,000 as a hit, and raise the share of hits. Views come from breakouts, not from every video doing fine.

| Posts a month | Average needed per post for 1M | Same post on 3 platforms, average each |
|---|---|---|
| 30 | 33,333 | 11,111 |
| 60 | 16,667 | 5,556 |
| 90 | 11,111 | 3,704 |

A sensible ladder (opinion): months 1 and 2, 45 to 60 ideas a month on three platforms, normal video above 1,000 views, 1 in 10 a hit. Months 3 and 4, normal above 3,000, 1 in 5 a hit. A million a month usually needs a few thousand followers per platform first.

## Commands

`LAB` is `python "<skill folder>/scripts/lab.py"`. The lab folder defaults to `~/ShortsLab/<brand>`.

```
LAB init   ~/ShortsLab/brand --brand "Brand"
LAB add    ~/ShortsLab/brand --planned --title "..." --hook question --structure curiosity-sandwich --bridge clue --emotion fear --visual faceless-broll --cta search-name --topic scams --seconds 36 --bridge-at 19-25
LAB edit   ~/ShortsLab/brand V001 --posted 2027-01-05 --url https://...
LAB score  ~/ShortsLab/brand V001 --platform youtube --hours 72 --views 8400 --stayed 71 --avg-pct 84 --shares 40 --clicks 12 --sales 0
LAB import ~/ShortsLab/brand results.csv
LAB report ~/ShortsLab/brand
LAB next   ~/ShortsLab/brand --n 10
LAB pace   ~/ShortsLab/brand
```

Read every video at the same age, 72 hours by default, once more at 7 days. On YouTube use engaged views and "Stayed to watch", because public views count every start. Leave boosted posts out.

Give each video its own tracked link or code when the platform allows it. Without that, nobody can say which script sold.

## Reading the report

The report compares each video with the account's normal video, pulls small samples toward normal, and weighs all tags together, so a weak hook does not get praised because it always came with a strong visual. When it says two tags cannot be separated, the next batch should use one without the other.

In simulated accounts, a hook that truly tripled views was marked DO MORE in about 4 in 10 accounts after 24 videos and 7 in 10 after 40, while 3 to 5% of tags with no effect were praised by luck. So:

- Under 10 videos: only look at the diagnosis of single videos.
- 10 to 25: act on big differences only, such as topic, visual format and hook type.
- Over 40: trust "DO MORE" and "CUT OR REWORK" more, and still retest a cut format once later.
- Never judge single words, emoji or colours. The numbers cannot see them.

## The four states

| State | Meaning | Do |
|---|---|---|
| LEARNING | under 10 scored | spread the bets: different hooks, structures and topics. Keep to one or two visual formats the user can really film |
| WORKING | at least one video at 3 times normal | repeat, merge, cross, and explore with the rest |
| FADING | the last 6 at under half the earlier normal | check whether similar accounts dipped too. If not, change visual format and topic together |
| STUCK | 10 or more and no breakout | change the system: new topic area, new visual format, new structure for 6 videos. Hook edits will not fix it |

## Merging winners

Copying a winner gives a weaker copy. Merging works like this:

1. Take the top 3 to 5 videos, the user's own first, then ones mined from the niche.
2. For each, write one line: "It won because of ___." Choose one part: topic, first frame, hook line, a turn, the ending, the visual.
3. Take the strongest part from each and build one new script. Two or three borrowed strengths is plenty.
4. Change the subject completely, so the only thing the videos share is the mechanism.
5. Log which parts were merged in `--topic` or the script notes, so the result teaches something.

**Quick win for old videos.** Shorts that already got views but no clicks can still earn: film one horizontal YouTube video of about a minute (a vertical one becomes a Short) that shows the product working, put the link at the top of its description, and set it as the "related video" on those Shorts. It needs advanced features on the channel.

**Give slots to what sells.** If one topic or language brought most of the clicks or buyers, it gets 3 of the next 10 videos, in the format that gets views, with at least two of them in the first five. Go to 5 or more only after a second video confirms it. Naming a hidden winner and then giving it one slot wastes the finding. Every plan also carries one or two straight sales videos, and the full script goes to the video most likely to sell.

The planner's lines are REPEAT, MERGE, CROSS, SALES and EXPLORE. CROSS lines are the most valuable: the subject of a video that brought buyers, told in the format of one that brought views.

## Diagnosis

Check in this order. Thresholds marked * are opinion; the account's own median is the better yardstick.

| Pattern | Cause | Fix |
|---|---|---|
| Stayed to watch under 60% | hook or first frame | keep the body, write 3 new openings |
| Leaves between 5 and 17 seconds | facts pile up with no progress | each fact must rule out a guess; give the partial answer earlier |
| Falls faster during the product than in the 6 seconds before* | feels like an advert | shorten, or make the product the clue |
| Survives the product, leaves after | weak return | the bridge's last line must point back at the question |
| Good retention, few views | topic too small | same format, wider human problem |
| Many views, few sends | nothing to repeat to a friend | add one fact people would say at dinner |
| Many views, few clicks | the product moment is weak, wrong viewers, or no clear step | make the product do something the answer depends on; name the buyer; one CTA that works on that platform. A new opening will not fix this |
| 100 clicks, no sale* | page, price, payment, trust | stop writing scripts and fix the page |
| Signups, no buyers | payment method, price, weak first use | see the payment table in business-brain.md |
| Everything falls at once | platform change | compare with similar accounts before changing anything |

## After each review, write it down

Add dated lines to `playbook.md` in the lab: what the numbers showed, how sure we are, what changes next. Three to six lines. Read it before writing the next batch. Delete lines that later results disprove.
