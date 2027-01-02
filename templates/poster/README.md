# PACAR POSTER style (all PACAR Shorts from 2026-12-29)

**Read `GROWTH.md` in this folder before choosing the topic, title and first frame. Siamak asked for it on 2026-12-31; its title rules replace the "What Does ... Do?" habit.** Where meta.json is mentioned there, save it as `shorts/meta/<target date>.json`.

Siamak chose this look (flat retro car posters he collected): bold flat colours, 2-4 hard shade steps, diagonal stripes, long flat
shadow, big heavy type. The part is cut open in that look, and at the end the car it belongs to drives off with its sound.
1080x1920, 30 fps, 24-30 s, no voice, seamless loop. First example: `../../shorts/2026-12-29-turbo.mp4` (these four scripts).

## Story of every video
1. 0-2 s HOOK: whole part, big question + one concrete number; a line of light slices it, the front half falls away.
2. 2-12 s HOW IT WORKS: 3 numbered cards (max 3-4 big words + one small line), one idea each; flows/motion in bright dots; 1-3 name tags
   with a leader line; one live counter at the bottom (rpm, km/h, bar, amps ...).
3. 12-18 s WHAT GOES WRONG: background wipes to a dark colour, the part really behaves badly (wobble, leak, smoke, slip), with the symptom
   a driver notices. Useful to viewers = saves and shares.
4. 18-21 s it closes, one maintenance tip, stripe wipe, the part flies into the car and becomes a round x-ray badge where it really sits.
5. 21-25 s THE CAR: lights on, starts, revs, tyres smoke, drives off; mountains/city/road move; question for the comments.
6. last second: stripe wipe back to the exact first frame (loop).

## Files
- `turbo.py`  Blender (bpy, Cycles CPU, emission only, ~4 s/frame at full size on 2 cores). `mat(name, 4 tones, cut=+1/-1)` = cel material;
  cut=+1 keeps the back half, -1 the front half, cut faces are flat red. `lathe`, wheels, flows, timeline `setf(t)`.
  `python3 turbo.py OUT s 0.5,3,9` = stills (PCT=50 for fast tests); `python3 turbo.py OUT r 0 569` = range, skips finished frames.
  Also writes OUT/NNNN.json with projected label points (`PTS`).
- `car.py`    our own 80s turbo coupe (loft body, stripes by height, flares, wing, 5-spoke wheels, beams, tyre smoke, road with moving
  dashes). It re-uses the first part of turbo.py (up to `def lathe(`). Timeline: 1.15 start, revs 2.1 and 2.95, launch 3.55, gone 5.4.
  `body_mat(..., stripes=[(z0,z1,colour)])`, `RED` = body tones, `st` = body sections: change them for a new car.
- `comp.py`   2D poster layer: `bands` (stripes), `longshadow`, `wipe`, `title`, `tag`, counter, smoke, `carbg` (sun + mountains), x-ray badge.
  `TD=dir CD=dir python3 comp.py s 0,3,9 out.png` = contact sheet, `python3 comp.py r FROM TO out.mp4` = video part.
- `audio.py`  music from ../music/pacar_music.py, part effects, engine from ENGINE_DNA/09_Scripts/synth_engine.py with a custom rpm curve that
  matches the car timeline.
- `fonts/`    Archivo Black (H) and Archivo Bold (B), both SIL OFL.

## Rules learned
- Every video gets its OWN colour world (background, stripes, car colour, landscape: sunset mountains, night city, coast, forest road,
  desert, snow) and a different car body where it fits (coupe, hatchback, pickup, saloon, van, roadster). Two videos in a row must not look alike.
- The car is our own design: never copy a real model, no badges, no brand names as if it were one. Topic videos about a real engine may
  name the car in text only.
- Text: y 200-1500, off the right 140 px, never on top of the part or its shadow; check at phone size. Keep the part at 60-90 % of the width.
- Long shadow needs an empty lower right corner; the bright flows must read on it.
- Avoid coplanar faces (z-fighting) at the cut plane; use one closed profile per housing.
- Render frames in the background and resume; test at PCT=50 with a contact sheet first; compare first and last frame.
- Engine sound is synthetic: say so on screen (small) and in the description.
- Check facts with 1-3 searches; "can" instead of "will" when it depends.
- 2026-12-30 anti-roll bar (arb.py, arb_tl.py, comp_arb.py, audio_arb.py): mint/mustard/tomato, dark navy fault; coast with sea + islands; own hot hatch (cars/hatch.py) in mustard with green/cream/tomato stripes; inline-4 synth. Lesson: a wide flat part reads best in a 3/4 diagonal view from above (pitch ~.8); a helix stripe on the bar + up/down arrows make the twist visible; keep tags out of the counter row and show them one after another.
- 2026-12-31 DPF (dpf.py, dpf_tl.py, comp_dpf.py, audio_dpf.py): lilac/plum/amber/teal, soot-black fault; night city with lit windows and moon; own diesel estate (cars/wagon.py) in teal with cream/orange stripes; diesel inline-4 synth with clatter. Lesson: a long thin part fills the 9:16 frame when tilted ~35 deg on the cut plane (rotate about the camera axis); show channels as walls + coloured back strips; keep icons off the title line.
- 2027-01-01 planetary gear set (planet.py, planet_tl.py, comp_planet.py, audio_planet.py): cobalt/red/yellow/ivory, near-black fault; desert with mesas, cacti and a low sun; own 4-door saloon (cars/saloon.py) in ivory with cobalt/red stripes; inline-6 synth with automatic upshifts. Lesson: a round part reads best almost face-on (pitch ~.4); cut it by tracing a ring of light round the cover and popping the cover off; set the planet phase so (ZS+ZR)/3 is whole and check meshing in 2D first; marching-dash arcs on the gear plane show which way each member turns; a slipping held member turns BACKWARDS (reaction torque), output lags while input flares.
- 2027-01-02 halogen vs xenon vs LED (head.py, head_tl.py, comp_head.py, audio_head.py, head_lamps.json): forest green/hot pink/lemon/cream, near-black plum fault; snowy pine forest at dusk with falling snow; own compact SUV (cars/suv.py = wagon lifted, wheels scaled in x/z only, dark arch cladding) in raspberry with cream/lemon stripes; boxer-4 synth. Lesson: light rays computed with real reflection on the paraboloid (head_tl.rays) make the optics exact and the off-focus retrofit glare honest; semi-transparent glass at 8 samples is grainy, so smooth only dense-speckle areas in comp (a high-sample re-render costs ~80 s/frame); ground beams seen edge-on vanish, so add 2D lamp glows + beam cones from projected lamp points (cars/suv.py proj).
- 2027-01-03 blow-off valve, Tuning Truth (bov.py, bov_tl.py, comp_bov.py, audio_bov.py): apricot/purple/turquoise/magenta/butter, near-black purple fault with MYTH (red) / TRUTH (green) pills; dusk racetrack with grandstands, floodlights and red/white kerbs; own open roadster (cars/roadster.py = hatch with no roof, raked screen, seats, speedster humps, kerbs parented like the dashes) in turquoise with purple/butter/magenta stripes; turbo inline-4 synth with a psssh only on the driving upshifts (no boost when revving standing still). Lesson: show the part IN its system (charge pipe + throttle plate + reference hose) so cause and effect read without words; a vertical light blade + the front half tipping toward the camera and falling is a new cut; drive piston, spring (vertices rebuilt per frame), flows and the on-screen bar counter from one timeline module so the physics stays consistent; keep every tag at one row (y~490) between the card and the part.
