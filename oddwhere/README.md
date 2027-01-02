# Oddwhere: short surreal 3D videos about real, strange things (English)
**Read `GROWTH.md` too: it says how each video must win views and followers, with a quality gate before queueing.**
Notion plan, story bank with sources, world library: https://app.notion.com/p/445f35c4ea7d8123a8d6e6d62483e0ee
Folders: `kit/` shared tools, `eps/epNN/` one episode, `videos/epNN.mp4` + `epNN-cover.png`, `queue/YYYY-MM-DD.json` what is published that day, `episodes.json` order + status, `brand/`. A file `LIVE` exists only when publishing is connected.

## Rules (from Siamak)
- True stories only. Open and read the sources again before writing. No number without a source; if sources conflict or a page can't be read in full, leave the number out or say so on screen ("a later report said"). Old news in the past tense. Each story's cautions are written next to it in Notion: follow them.
- No footage, photos, music or logos of others. The Pinterest pictures are mood references: take palette and feeling, never copy a scene. Every scene shows "3D illustration. Source: ..." at the top.
- YouTube refuses money to templated channels. Every episode gets its OWN world (episodes.json `world`), its own objects, its own story shape and kind of hook. Don't reuse ep01's scene list, headline positions or ending line.
- Free tools only. No Kling, no invideo credits. No medical promises, politics or gore.

## Make an episode
0. `bash kit/setup.sh`, then `export KOKORO=~/kokoro`.
1. Copy `eps/ep01/*.py` to `eps/epNN/`. ep01 is the finished example with still pictures; ep02 has really animated scenes (`film.py ... SCENE FRAMES`, resumable `render.sh`, about 50-70 s per frame per core at 66 %, so start renders early).
2. `say.py`: list of (scene, spoken text, caption text, pause). Numbers spelled out for the voice, digits in the caption. 62-80 s, 150-190 words. First line = the strange fact, said within 2 s. Last line = a real surprise. Writes vo.wav + cues.json. Then `python3 ../../kit/caps.py` (cap.json, captions.srt).
3. `film.py PCT SAMPLES OUT.png SCENE [depth]`: Blender Cycles. Worlds are the palettes in Q plus `deco` (cacti, trees, mushrooms, arches, pines...). `WORLD=<name>` puts all scenes in one world: use ONE world per episode. Write new objects for the story in new `elif SCN==...` blocks (helpers: box, cyl, tor, lathe, tube, ring, heap, coins, truck, blob, arch). Colours: skies must be rich, not grey; one strange thing gets the accent colour. Preview at `25 8`, make a contact sheet, LOOK at it, fix, then final at `100 26 ... depth` (about 2 min per still on 2 cores; run them in the background). Moments of change = two renders of the same scene (A/B) that the compositor grows or cuts between.
4. `comp.py s t1,t2,...` writes test frames; `comp.py v FROM TO out.mp4` renders frames. Edit `frame(t)`: one branch per scene, camera drift through `cam()`, headline in the sky, captions at y 1392. Keep y 0-150, y>1530 and the right 110 px free of text (app buttons). Zoom beyond 1.2 needs flat=1, otherwise edges tear.
5. `mus.py`: original music + effects made in numpy. Change key, tempo and instrument per episode; move the effects to the new cuts. Needs st.json only if you keep the st[...] references.
6. Render in two halves in parallel, join with concat `-c copy`, add sound with loudnorm I=-14 TP=-1.5. File must be H.264/AAC 1080x1920 30 fps, under 60 MB.
7. Look at a sheet of ~25 frames of the FINISHED file: text clipped, overlapping, unreadable, torn edges, wrong numbers? Fix before queueing.
8. Cover: one strong still, max 5 words. `meta.json`: title (max 60 characters, no hashtags), description (YouTube: 1-3 sentences, one question, the 3D/voice note, sources, 3 hashtags), caption (Instagram/Facebook, 5 hashtags).

Notes from ep03: camera-only sky + 'Khronos PBR Neutral' view (end of film.py) gives rich, clean colours; `anim(..., dy=)` moves a picture down to make room for the headline; `build.sh` does step 6. About 460 frames at 66 % took 2.5 h on 2 cores.

Notes from ep04: `prev.sh "scene:frames:3,20 ..."` gives quick low-res looks (22 %, seconds per frame); test the whole layout with those before the finals. 714 frames at 66 %, 8-10 samples took 3.5 h on 2 cores (about 33 s per frame per core). Never call a scene variable `L`, `N`, `w` or `r` in a `pose()`: the light code at the end of film.py overwrites them. Look at every frame of fast moves (objects cutting through each other).

Notes from ep05: every scene is its own function (`sc_name()`), so names can no longer clash with the light code; `pose(t)` runs in real seconds and reads the spoken moments from cues.json, so pictures follow the voice without extra timing in comp.py. `lay.py t1,t2,...` renders only the needed frames in low quality and composes them: check the full layout with it before the finals. 5 samples look the same as 9 and are 30 % faster. 754 frames took 3 h on 2 cores. `kit/caps.py` now keeps captions in step with each spoken sentence.

Notes from ep06: `DQ=BALANCED DP=FAST` (faster denoiser, looks the same) brings a frame at 66 % to about 20 s per core: 904 frames in 2.4 h on 2 cores. `INC=5 python3 film.py 17 4 tt/x scene N` gives a quick motion sheet of a whole scene: look for stretches where nothing moves. Composing 74 s takes about 8 min: start build.sh in the background. `Sweep` in film.py is a ribbed body or pipe along any path that can bulge and change colour. `anim(dy=)` now repeats the sky at the top instead of mirroring it. Sources gave 10:50 and 10:53 for the 1910 stop, so the video says "just before eleven".

## Queue file
`queue/YYYY-MM-DD.json` = {"video_url","cover_url","title","description","caption"}; URLs = https://raw.githubusercontent.com/SIAMAK-PACAR/PACAR-/oddwhere/oddwhere/videos/epNN.mp4 (check HTTP 200 after the push). One per day, never the same episode twice. Status in episodes.json: todo, ready, queued:DATE, published:DATE.
