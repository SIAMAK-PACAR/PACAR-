# Growth and income (asked by Siamak on 2026-12-29: every video must be made to win followers and views, and lead to income)
Read this before writing a script. Technical accuracy and the README rules come first: never a hook the story does not keep, never bought or fake engagement, never the same video posted twice.

## Before making
- Choose the strongest angle, not the first one: write 5 opening lines, keep the one that makes a stranger stop. It must be understood without sound and without knowing the channel.
- Second 0-2: the part is already moving or being cut, with the hook as large text (max 7 words). No logo, no greeting, no slow start.
- Every 5-8 seconds something new: a new picture, number, turn or question. Cut every sentence that adds nothing. Shorter is better than padded.
- Open a question early and answer it only near the end. No voice here: the pictures and cards must carry it. The last picture should lead naturally back into the first one, so the video can be watched again.
- In the car scene near the end: one real reason to follow (tomorrow's part), short, on screen. The loop back to the first frame stays.

## Text around the video
- Title: curiosity plus a concrete thing (place, number, object), under 60 characters where the README allows it. No lie, no all caps.
- First caption line repeats the hook. One easy question people can answer in a word. 3-5 exact hashtags.
- Cover: one object, high contrast, max 5 words, readable at thumb size.

## The 10-step view method (Siamak, 2026-12-31: use it on every channel)
He sent ten YouTube prompts and asked that all his channels use them on every platform. Rewritten here as steps; the accuracy rules above always win.
1. RIVALS (first Monday of the month): find 5 channels on the same subject with their top videos and public views. Note topics with at least 3x that channel's usual views, title shapes that repeat, and what commenters ask that nobody has answered. Write 5 gaps under "Tests". Learn the pattern, never copy a video, title or picture. What you cannot see, say so.
2. IDEAS: score the next topics out of 10 for "would a stranger tap or stay". Make the strongest first where the order is free; an idea under 7 waits or gets a better angle.
3. TITLE: write 20, under 60 characters (fewer if the README says so), words a 10-year-old knows, one curiosity gap, a number or a concrete thing where it is true. Score curiosity and clarity, keep the best. The video must fully deliver it.
4. FIRST FRAME / COVER: sketch 3 concepts, at most 3 elements and 3-5 big words that do NOT repeat the title. Pick one. For a long video leave the bottom right corner empty (the time stamp sits there).
5. SCRIPT: keep the title's promise at once, open one question that is answered only at the end, give every section a new reason to stay, stop right after the payoff.
6. BORED-VIEWER CHECK: read it as someone about to swipe away. Mark the 5 weakest moments, fix or cut them, replace vague words with a real detail from the source. Add no new facts.
7. SHOT LIST: one row per line: words, picture, movement, sound, on-screen text. In a Short something changes every 2-4 seconds; in a long video every 3-5 seconds in minute one, then every 5-8.
8. PACKAGE per platform (next section).
9. REVIEW (Monday): weak first seconds = opening problem; people leave in the middle = content problem; views but no followers = no reason to come back. Name one thing to stop, one to keep, one to improve. Change only that one thing for a week. Too little data? Say so.
10. FOLLOW-UP: a video with 3x the channel's usual views gets a true sequel on the same subject within a week, not a copy.

## Each platform gets its own text (working rules, test them)
- YouTube Shorts: the title is a question or a surprise. First description line answers "what is this" with the words people search for. 3 hashtags.
- Instagram Reels: first caption line = the hook; then one useful fact worth saving or sending to a friend; one easy question; 3-5 exact hashtags.
- Facebook Reels: 1-2 plain full sentences that tell the story, then a question people like to answer from their own life. 0-2 hashtags.
- TikTok: spoken, short, one line plus one question, search words inside the sentence, 3-5 hashtags. Hook text on screen in the first second.
Always write all four texts into meta.json as "platforms": {"youtube": {"title","description"}, "instagram": "...", "facebook": "...", "tiktok": "..."}. The queue file keeps its present fields: Make reads only those, so never rename or remove them. Text for a platform that is not connected is kept ready; never post it by hand or through another tool.

## Quality gate: queue only if every answer is yes
Would I stop scrolling at second 1? Is the main fact clear without sound? Is there a surprise after the middle? Does it look different from the last 5? Is every number or story detail checked? Otherwise improve it before queueing.

## Learn from the numbers: every Monday run
Metricool returned empty view numbers for this channel on 2026-12-31, so open the public page https://www.youtube.com/channel/UCBhN4gCzxoN-iuwilN9EMgQ/shorts in the cloud browser and note views per video in `growth.json` (date, episode, views, subscribers, type of hook, topic, length). Compare videos of the same age only. When 7 or more videos are out: name the best and the worst, say the most likely reason as a guess, and change ONE thing for the next week; write it under "Tests" below. Do more of what works, drop topics that fail twice. Report it to him in one extra Persian line. Never promise views or income.

## Income facts (checked 2026-12-29, check again before telling him)
- YouTube ad income, confirmed on YouTube's own blog 2026-12-31: a channel that joins from 2027-02-01 needs 1,000 subscribers plus 8,000 public watch hours in 365 days OR 20 million Shorts views in 90 days (before that date 4,000 hours or 10 million). The lower step (fan funding, shopping) stays at 500 subscribers plus 3,000 hours or 3 million Shorts views. Views in the Shorts feed do not count as watch hours, so a longer video (8-10 min) is needed next to the Shorts.
- YouTube refuses mass-produced, near-identical videos ("inauthentic content"): variety is an income rule, not only taste.
- Facebook Content Monetization is by invitation, for original content; Sweden is reported as eligible. Post regularly and only our own videos.
- Instagram: reach. No reliable direct income.

## What the first 40 Shorts show (public page, 2026-12-31, 27 subscribers)
- Best: "What Happens When You Press the Brake" 47K, "Cut Springs vs Coilovers: The Truth" 3.3K, "Why Tuned Cars Pop and Bang Off Throttle" 1.9K, "Why BMW's Straight-Six Is So Smooth" 1.7K, "Why Brakes Squeal (and When to Worry)" 1.4K.
- Weakest: "What Does a ... Do?" about a part most people never think of: fuse 183, relay 293, lambda sensor 320, catalytic converter 393.
- Middle view count by title shape: "Why ..." about 1,350; "How Does ... Work?" about 990; "What Does ... Do?" about 390 (without the one-day-old anti-roll bar). A hint, not proof: styles, topics and ages differ.

## Titles for PACAR (from the 2027-01-02 video on)
Start from what the DRIVER does, hears, feels or pays for, not from the name of the part. Still a true question or statement, max 45 characters.
- "What Does a Relay Do?" -> "Why Does Your Car Click?"
- "How Does a Wheel Bearing Work?" -> "Why Does Your Wheel Hum?"
- "What Does a Fuse Do?" -> "What Kills Your Car's Fuse?"
Best shapes: "What Happens When You ...", "Why Does Your ...", "X vs Y: The Truth". Use "What Does ... Do?" only if none of these is true. The big question in the first frame follows the same rule in other words. Keep the weekly plan of car systems; within a day's list you may take the item with the strongest everyday feeling first, if it has not been done.

## Tests
- Test 1 (2027-01-02 to 01-08): driver-feeling titles against the part-name titles before them. Compare on Monday 2027-01-11, same age only.
- Follow-up due: the brake pedal video is 14x the next best one. Within two weeks make a new, technically exact video on the same feeling, for example ABS ("Why Does the Pedal Shake?"). The caliper stays fixed, only the disc turns.
