# Shahnameh Shorts (Persian, code-drawn animation)
Folders: `kit/` shared engine, `eps/epNN/` one episode, `videos/epNN.mp4` finished files, `queue/YYYY-MM-DD.json` what to publish that day, `episodes.json` order + status, `LIVE` exists only when the YouTube channel is connected.

## Make an episode (work inside eps/epNN)
0. `bash kit/setup.sh` once per machine.
1. Read the story (ganjoor.net, iranicaonline.org). Write `lines.json`: 11-13 spoken lines, colloquial Persian, 75-95 s in total. Line 1 = curiosity question; last line = "قسمت بعد: …". Add short vowels (َ ِ ُ ّ) to words the voice may misread. Never state a detail two sources disagree on.
2. `python3 ../../kit/voice.py` prints phonemes + what a speech recogniser hears. Fix wrong stress/vowels in table R of kit/voice.py (names especially), rerun.
3. `captions.json`: per line a list of on-screen chunks (max ~28 letters, no vowel marks, same words as spoken). `python3 ../../kit/cues.py`. If a chunk snaps to the wrong pause, set its time in `cues_fix.json` (see ep02).
4. `scenes.js`: `const SC=[ (t,d)=>{...}, ... ];` one function per line, t = seconds since the scene began. See ep01. Panel is x 58-1022, y 130-1352, floor about y 1215, feet about y 1262. Tools in kit.js: P() person (hat, robe, beard, arms h1/h2 as hand targets, items i1/i2, walk, lean, halo, cape), hall(), sky(), hill(), cloud(), damavand(), door(), throne(), simurgh(), snake(), scroll(), mace(), banner(), smoke(), rays(), plate() name tag, cached() for static art. Recurring heroes live in cast.js and look identical every episode; add new ones there (Rostam, Zal with white hair, Rakhsh, ...). New drawing tools go in kit.js. Since ep02: horse(), baby(), feather(), heart(), chick(), nestB()/nestF(), crag(), bed(), drop(), simurgh(...,{fold,rot,rider}); hats khud, scarf; cast SM() Sam (old:1 = white beard), ZL() Zal (wild:1 = nest coat), DY() nurse. Rudabeh is teased at the end of ep02 (black hair, gold band, dark pink robe). Everything depends only on t.
5. `audio.py`: start from ep01's; keep the instruments and mixer, change mood per line and the sound cues. Writes build/mix.wav (-14 LUFS, voice clearly on top).
6. `still.py` (or `scene_still.py 3:1.2,4`) at 3+ times per scene and LOOK: nothing clipped, no overlaps, faces visible, hands not over faces, text joined and correct. Fix.
7. `render.py` -> videos/epNN.mp4 under 4.7 MB. Look at 12 frames of the finished file.
8. `meta.json`: title (max 95 chars, ends with "| داستان‌های شاهنامه، قسمت N #shorts"), description. No < or >.
## Style
Flat 2D, thick dark outlines, Persian arches, lapis/turquoise/gold. Every scene has its own action, not just people standing. Violence stays symbolic: no blood, no gore. Original designs only. Music is always our own.
## Publishing
Make scenario 10405083 "Shahnameh → YouTube (daily)" runs every day at 19:30 Stockholm. It reads `queue/<today>.json` = {"video_url","title","description"} from this branch, checks that the connected channel is @iranhistooriii, and uploads the Short. No file for the day = nothing is posted. Never run it by hand while today's queue file exists and the episode is already out: it would post twice.
