# PACAR PIXEL template (Shorts, 1080x1920, 24 fps, 20-25 s, seamless loop)

Look: retro pixel art with real 3D depth. Blender Workbench renders the mechanism at 270x480 (that IS the pixel grid),
Python/PIL draws background + particles on the same grid, a fixed 46-colour palette is applied (Floyd-Steinberg),
then 4x NEAREST upscale and the UI (Press Start 2P, ../fonts, OFL) is drawn on top.

Files
- `pixel_render.py`  bpy helpers: `setup_scene()` (Workbench, Standard view transform, transparent film, outline, cavity, shadow),
  `mat`, `box`, `cyl`, `half_tube` (cutaway liner), `torus`, `pipe_path`, `place_between`, `make_camera`, `aim`, `proj`
  (3D -> 270x480 pixel coords for particles/labels), `render_frame(path, set_state, t, dt, k)` (k sub-frames averaged = motion blur).
- `pixel_compose.py` PALETTES per system (engine night-orange, parts copper/teal, suspension ice, exhaust ember, gearbox steel/gold,
  electrical neon, body mint, tuning purple/orange), backgrounds (`bg_garage`, `bg_dusk_road`; add rainy city / test track),
  particles (`dots`, `flow` along a projected path, `sparkle`), `build_palette` / `quantise` / `up`,
  `UI` (card = big title in a dark box with 6 px border, `counter`, `chips`, `label` leader lines, `logo`, `small`), `gauge_lo`, `pop_scale`.
- `scenes/m177_scene.py`, `scenes/compose_m177.py`, `scenes/audio_m177.py`: first video (AMG M177 hot-V V8, 2026-12-07). Copy these three for a new topic.
- `scenes/valvetrain_scene.py`, `scenes/compose_valvetrain.py`, `scenes/audio_valvetrain.py`: 2026-12-08 valves, cams + timing chain
  (inline-4 DOHC, exact flat-tappet lift from the lobe polygon, chain on a convex hull, rear chain view). First NON-engine-sound video:
  music = `../music/pacar_music.py make_chiptune()` (tempo/energy sections follow the slow-mo ramp, hits on each x2) + 8-bit
  effects synced to the valve events. `pixel_compose.py` gained `bg_rainy_city`, `draw_pacar_car`, `xray_panel`.
- `scenes/springshock_scene.py`, `scenes/compose_springshock.py`, `scenes/audio_springshock.py`, `scenes/qcar_sim.py`: 2026-12-09
  spring vs shock (SUSPENSION, ice palette). Two corners side by side driven by a real quarter-car simulation (qcar_sim.py:
  350 kg sprung, 45 kg unsprung, 24 N/mm spring, tyre can lift off; shock bump 1400 / rebound 2800 Ns/m vs spring only).
  Vertical motion x2.5 (stated on screen). Damper cutaway with oil dots + jets through the piston holes (direction from the
  sign of the relative speed). `pixel_compose.py` gained `bg_test_track`. In that json, key "tyre" is a projected point
  (it shadows the sim's tyre force) - recompute forces from qcar_sim in the compose script.
- `scenes/manifold_scene.py`, `scenes/compose_manifold.py`, `scenes/audio_manifold.py`: 2026-12-10 exhaust manifold (EXHAUST & FUEL,
  ember palette). Valvetrain engine + modelled 4-into-1 manifold (flange, runners, collector, downpipe, lambda boss). Gas pulses
  follow each cylinder's projected path (chamber -> valve gap -> port -> runner -> collector -> downpipe) only while/after its
  exhaust valve opens, so 1-3-4-2 is visible. Manifold colour follows heat(t) (per-frame material colour; glow exaggerated, said
  on screen). Background garage, car scene on the dusk road with an ember-tinted x-ray panel. Audio: puffs on every exhaust-valve
  opening, heat hiss, wind.
- `scenes/clutch_scene.py`, `scenes/compose_clutch.py`, `scenes/audio_clutch.py`: 2026-12-11 clutch (GEARBOX, steel/gold palette).
  Single dry plate, push-type diaphragm: flywheel + pressure plate + cover turn with the engine (parented to an empty), disc +
  input shaft + gear with the gearbox; `story(t)` (shared by compose + audio) gives engine rpm, gearbox rpm, pedal, clamp;
  rotation angles are integrated with the slow-mo rate. Fingers re-placed every frame (tips pushed toward the engine, plate
  lifts). Compose: ENGINE/GEARBOX rpm counters (gearbox turns red while they differ), power-flow dots crank->gear only while
  clamped, slip sparks, pedal pictogram + rpm gauge on the low-res layer, test-track bg, rainy-city car scene.
  Lesson: small bright particles vanish in quantisation - add a swatch image of their colours to build_palette (reserves slots).
- `scenes/fuse_scene.py`, `scenes/compose_fuse.py`, `scenes/audio_fuse.py`: 2026-12-12 car fuse (ELECTRICAL, neon palette).
  Whole circuit: battery + -> 10 A blade fuse (cutaway housing, blades, bridge with a split NECK that shrinks into blobs) -> wire
  -> bulb -> body ground -> strap -> battery -. Story in REAL ms (integral of the slow-mo rate): short at 12.5 ms, 60 A = 600 %
  (Littelfuse ATO opens <= 100 ms), melt at 87.5 ms, arc 25 ms; real-speed replay at 13.5 s. Current dots follow the lamp path
  or the short path (cumulative phase PH scaled by rate and sqrt(I) so speed changes never jump). Wide shots put the step card
  LOW (y=1120) and frame the circuit high. Bulb/neck glow drawn as dithered discs on the RGBA layer (`_disc_dither` must be
  imported explicitly: `import *` skips underscore names). Car scene: dusk road + x-ray fuse box (single still).
- `scenes/latch_scene.py`, `scenes/compose_latch.py`, `scenes/audio_latch.py`: 2026-12-13 door latch (BODY, mint palette). Rotary
  latch seen along the striker bar: fixed B-pillar + U-bolt striker, door side (empty `door`, moves by dx = XREST - xs) with
  housing/throat, ROTOR = extruded outline (ratchet rim function `rim(phi)` + radial slot; while the striker is in the slot the
  rotor angle is exactly atan2 to the striker), PAWL found each frame by scanning from its inner stop until the tooth clears the
  rim (so it rides the ramps and drops behind the secondary/primary steps by itself), handle rod + sliding coupler + lock
  actuator (locked = coupler slid past the pawl tab, rod misses). story(t) gives xs/rotor/coupler/rod/state/gap; T_CLICK1/2
  are solved from it. Counters: GAP mm + latch state; real-speed slam with a world-fixed camera (key `follow`=0). Car scene on
  the test track with an x-ray latch at the door seam. Facts: FMVSS 206 fully latched 11,000 N, secondary 4,500 N.
- `scenes/flat6_scene.py`, `scenes/compose_flat6.py`, `scenes/audio_flat6.py`: 2026-12-14 Porsche 911 (992) 3.0 twin-turbo
  flat-six (ENGINE, night-orange). Horizontal cylinders (bank L = +Y, R = -Y), each opposed pair on its own pins 180 deg apart,
  pairs 0/120/240 -> opposite pistons move out together; firing order 1-6-2-4-3-5 asserted from the geometry (F per cylinder
  = F0 + 240k, +360 for bank R). Whole crank is parented to one empty (simpler than per-web posing). Intake on top, exhaust
  underneath -> log -> one turbo per bank at the rear, intercoolers above the engine. Flywheel omitted so the front view shows
  the crank. Close view uses camera roll +90 (cylinder vertical, head on top). Wide shots (t >= 8.3) put the card at the TOP
  (y=350), chips at 600 and the x2 pop at 1330. Car scene: original rear-engined PACAR coupe in the rainy city, x-ray panel
  above the engine behind the rear axle. synth_engine.py gained BOXER_6. Audio fix: the real-speed section is the reference
  level and the slow-mo thumps (only < 500 deg/s) are scaled to 0.55 of it, so the roar at FLOOR IT is not quieter than slow-mo.
- `scenes/piston_scene.py`, `scenes/compose_piston.py`, `scenes/audio_piston.py`: 2026-12-15 piston, rings + con rod (ENGINE PARTS,
  copper/teal). Single cylinder, EA888-class numbers (bore 82.5, stroke 92.8, rod 144): exact slider-crank, piston = half solids
  + half tubes (crown, lands, groove roots, skirt) parented to one empty, rings = half tubes in the grooves (top, 2nd, 3-piece oil
  ring: 2 rails + expander), crank (pin + far web/counterweight from a convex hull + journal) parented to an empty turning about X,
  rod parts parented to an empty at the crank pin aimed at the wrist pin. Ring close-up: camera straight at the cut face tracking
  the ring pack (an oblique close view was unreadable). Close views put the card LOW (y=1080) so the chamber stays visible; wide
  views card at 400 + chips at 600. Counter = live piston m/s (visual rate) while slow, PEAK m/s once blurred. Lesson: at 1/4 and
  faster the mechanism is a blur - use that card for a fact that needs no detail (here ~2,500 g at TDC, 6000 rpm).
- `scenes/strut_scene.py`, `scenes/compose_strut.py`, `scenes/audio_strut.py`: 2026-12-16 MacPherson strut (SUSPENSION, ice palette).
  Front-left corner, body-fixed frame (road moves by -zs), real travel from qcar_sim (30 km/h, 70 mm x 1.5 m hump; set Q.V/HB/LB
  before Q.sim - a sharp 0.5 m bump throws the wheel off the road). Exact kinematics: lower arm on a Y-parallel pivot, knuckle +
  damper tube + wheel = one rigid body (empty KN, matrix_world set each frame); for each arm angle the knuckle angle is solved so
  the damper axis passes through the top mount; travel -> arm angle by brentq. Steering = rigid rotation about the steering
  axis T -> ball joint, tie-rod length kept (rack end slides). Spring/rod/seats placed along the current damper axis.
  Real-speed section REPLAYS the bump from tau=-0.05. Lessons: a pure front view of a wheel is a grey slab and unreadable in
  9:16 - use a 3/4 view from outboard for wheel/arm shots; oil dots only in front views (in 3/4 the tube is behind the tyre);
  leader lines must not cross a card (drop the label instead).
- `scenes/cat_scene.py`, `scenes/compose_cat.py`, `scenes/audio_cat.py`: 2026-12-17 catalytic converter (EXHAUST & FUEL, ember).
  Static model (only the camera moves): vertical close-coupled cat built from half shells of revolution (`half_revolve`,
  back half y >= 0) + a dark inner liner so the inside reads as inside, honeycomb = thin plates x = k*pitch (edge-on) and
  y = j*pitch, cut on y = 0 so the first channel row is open; lambda sensors before/after. NEW: the scene stores the camera
  per frame (`Mi`, `th`) and compose projects thousands of particles itself with numpy (`project`), so no per-particle json.
  Gas on a volume coordinate (ds/dz = open area / brick open area): same mass flow is fast in the pipes, slow in the brick;
  each pollutant converts at its own depth (colour change + sparkle), HC also spawns a water dot. Gas layer is composited
  AFTER quantise (bright species colours survive) and the gauge is drawn on that layer so dots never cover it.
  Close views of the brick at camera distance ~3 (6 channels across) read far better than ~1.75 (grey slabs).
- `scenes/dsg_scene.py`, `scenes/compose_dsg.py`, `scenes/audio_dsg.py`: 2026-12-18 dual-clutch gearbox (GEARBOX, steel/gold).
  Side-by-side dry double clutch (DQ200-style): engine-driven centre plate + two pressure plates (parented to ENG, slide in X),
  clutch 1 disc -> SOLID inner shaft (3rd, 1st pinions), clutch 2 disc -> HOLLOW outer shaft (2nd, 4th). Real spur gears from
  `gear_mesh()` (trapezoid teeth, module 0.1, centre distance 2.6; pinion teeth centred at -90 deg, driven gear offset by half a
  pitch, driven angle = -pinion angle * Np/Nd -> exact mesh). Driven gears always turn with their pinion; sleeves turn with the
  output shaft and slide onto dog rings (`sleeve_x`). story(t): output rpm ramps, c1/c2 crossfade on each swap, shaft speeds
  tied to the engaged gear with synchro ramps while a sleeve crosses neutral; angles integrated once into a table (fast).
  Compose: particles (power flow per clutch: gold odd / blue even, outlined 2x2 dots) are drawn on a separate RGBA layer and
  composited AFTER quantise (no palette swatch needed), C1/C2 clamp bars under the counters, garage bg, dusk-road car scene.
  Lesson: pressure plates face the camera in 3/4 views and hide the discs - use near edge-on views (small X offset) for clutches.
- `scenes/relay_scene.py`, `scenes/compose_relay.py`, `scenes/audio_relay.py`: 2026-12-19 car relay (ELECTRICAL, neon palette).
  ISO mini changeover relay, cover off: coil (85/86) on an iron core, L-shaped yoke, hinged armature (parented to an empty at
  the hinge) held up by a return spring, moving contact between 87a (rest, above) and 87 (pulled in, below), copper strap 30 ->
  hinge. Datasheet-class numbers (TE V23136): ~114 ohm coil -> ~0.1 A, operate ~8.5 ms, release ~4 ms; load = 20 A radiator fan.
  story(t): switch events in REAL ms (ON 2, OFF 29, ON 130; replay ON 13.9 s / OFF 15.7 s), armature pos, coil current
  (L/R 3 ms), contact NO/NC, load current, fan rpm + angle integrated once in real ms (spin-up tau 350 ms, coast 1500 ms).
  Compose: control current (magenta, thin), load current (cyan, thick), magnetic-circuit dots (yellow, close views), contact
  sparkle, dithered blur disc for the fast fan; all on an RGBA layer AFTER quantise. Audio events are read from story()
  (ignore the hard cut at 13.5 s, it is not a switch event). Lesson: a cut into a replay makes state "jump" - filter those
  instants out of event detection; counters (top-right) occupy y 250-370, so cards start at y 400.
- `scenes/valve_scene.py`, `scenes/compose_valve.py`, `scenes/audio_valve.py`, `scenes/valve_story.py`: 2026-12-20 active exhaust
  valve (TUNING TRUTH, purple/orange). Vertical rear muffler cut open: straight tube S (perforated in the middle chamber, butterfly
  flap below the can on a Y shaft, electric actuator behind the pipe) + return tube R (mouth in the top chamber, perforated in the
  packed resonator). valve_story.py is shared by compose + audio: rate, rpm, load, real time, gas flow coordinate G, inline-4
  pulse times (2 per rev), flap(t). Compose: gas particles on two routes (route fixed at birth by the flap state, chambers slow
  the gas), pressure-wave FRONTS at the speed of sound (500 m/s) whose strength follows the route (dies on the long way,
  survives the shortcut), sound rings at each tailpipe sized by loudness; at 1/10 and faster the wave strength becomes a glow.
  Audio: synthetic INLINE_4 pulses on the same times, low-passed + quieter while shut, bright when open, actuator whir + clunk.
  Lesson: a flap is unreadable in a steep 3/4 view (face-on disc either way) - use a near-front view where shut = flat ellipse,
  open = thin vertical sliver; streak length must be capped (close cameras make 1/40 gas look like rain).
- `scenes/k20c1_scene.py`, `scenes/compose_k20c1.py`, `scenes/audio_k20c1.py`: 2026-12-21 Honda Civic Type R K20C1 2.0 turbo
  inline-4 (ENGINE, night-orange). Vertical cylinders (bore 86 / stroke 85.9), flat-plane crank (pins 1+4 at 0, 2+3 at 180),
  firing order 1-3-4-2 asserted; exhaust ports merge inside the head into ONE outlet -> single turbo (Honda: no separate
  manifold); boost -> intercooler -> plenum on the intake side. Close views look along the crank (-X) with no roll; from 8.3 s
  the block liners are hidden (`hide_render`) so the 3/4 views show all four pistons. Firing-order call-outs: the cylinder
  number pops above each crown when it fires (1/40 section). Car scene: original PACAR hot hatch on the dusk road (hz=262,
  by=340 keeps the car above the logo line), x-ray = end view of the sideways engine over the front axle.
  Audio = audio_flat6 with INLINE_4, single exhaust centred.
- `scenes/crank_scene.py`, `scenes/compose_crank.py`, `scenes/audio_crank.py`: 2026-12-22 crankshaft + counterweights (ENGINE PARTS,
  copper/teal). Whole inline-4 crank in one model: close view (t < CUT1) hides cylinder 1's front web/nose and all other throws,
  wide views hide liner/head; counterweights hidden + bearing caps red in the "NO WEIGHTS?" step. crank_scene is import-safe
  (geometry only built when run as a script), so compose + audio share rate/crank/pull_kg. Force arrows + oil on an RGBA layer
  AFTER quantise. Camera scale: px per unit = 1000 / distance, crank centre y = 240 + target_z * scale; cards at y=332 + chips 520
  leave the lower 2/3 free for the crank. A colour that appears in one section only (red caps) needs a palette swatch.
- `scenes/wishbone_scene.py`, `scenes/compose_wishbone.py`, `scenes/audio_wishbone.py`: 2026-12-23 double wishbone (SUSPENSION, ice).
  Exact planar four-bar in the front view: long lower arm (A -> B, 460 mm), short upper arm (E -> C, 229 mm, inclined slightly UP
  toward the wheel), knuckle = rigid B-C; C from circle intersection, travel -> arm angle by brentq. Gives -1.5 deg camber at +40 mm
  (sign check: E above C gave POSITIVE camber gain - the upper arm must rise toward the wheel). Coilover from the lower arm (62 %)
  to the tower through the upper wishbone fork. Bump = qcar_sim 80 mm x 1.5 m at 30 km/h; corner = 3 deg body roll (road tilted
  about the centreline in the body frame, outer wheel +40 mm -> tyre tilts 1.5 deg vs road instead of 3). Compose overlays
  (after quantise): ball-joint arcs (11 dots, 2x2 + outline), tyre line vs vertical / road normal, steering axis through both
  ball joints. Garage bg, rainy-city car scene with a 3/4 x-ray. Lesson: in front views keep the tyre's outer face left of
  lo x 230 (camera target ~0.6 units outboard of the knuckle), or camber lines land in the YouTube-button zone.
- `scenes/lambda_story.py`, `scenes/lambda_scene.py`, `scenes/compose_lambda.py`, `scenes/audio_lambda.py`: 2026-12-24 lambda sensor
  (EXHAUST & FUEL, ember). Heated zirconia thimble sensor in the top of a SHORT cut-open pipe (XP 3.6, so wide shots show the
  pipe ends and it reads as a pipe, not a floor); the pipe wall gets a hole under the boss (`pipe_part`, else its cut edge
  crosses the sensor). lambda_story: real time tau = integral of the rate; lean until 0.127 s, then rich/lean every 0.22 s (ECU
  loop), voltage first-order 0.1 <-> 0.85 V, FLOOR IT = open loop rich. The step boundaries land on the story switches, so
  the slow-mo labels stay honest. Particles: main flow (composition by parcel time tau - x/v), calm gas inside the slotted
  tube, reference air in the thimble, ions across the wall cut faces (count ~ voltage, simplified), +/- marks on the
  electrodes. Close views at distance ~9.6 (tube ~55 % width) fit between a 1-line card (y=400) and chips at 1276 + legend 1352.
- `scenes/tc_scene.py`, `scenes/compose_tc.py`, `scenes/audio_tc.py`: 2026-12-25 torque converter (GEARBOX, steel/gold). Whole
  converter as half bodies of revolution about X (`revolve` = closed (x, r) polygon over 0..pi, capped on the cut plane; `shell`
  = polyline + normal offset). Blades are FULL rings of flat plates clipped by a Boolean DIFFERENCE with a hidden cutter box
  (y < 0), so they turn through the cut correctly; joined parts that rotate need their transform baked (origin on the axis).
  Impeller (blue, engine) / turbine (gold) / stator (teal, one-way clutch) / lock-up piston + lining (colour follows the clamp).
  story(): Ni/Nt keyed in video seconds (launch shortened, said on screen), stator held until SR 0.88 (t_free), torque ratio
  2.0 - SR/0.88, oil circulation C ~ slip (0 when locked). Oil: 900 particles on the torus loop (phi) + theta integrated per
  frame with the speed of the element they are in; only theta within 0.3 rad of the cut plane is drawn. Car scene: test track.
- `scenes/arb_story.py`, `scenes/arb_scene.py`, `scenes/compose_arb.py`, `scenes/audio_arb.py`: 2026-12-30 anti-roll bar (SUSPENSION,
  ice). Whole front axle: each corner = wishbone_scene's exact four-bar (imported), the right corner is the same build under a
  parent empty with scale x = -1 about the centreline (build everything while the root is identity, then mirror; set KN via
  matrix_basis, coilover in local coords). Bar = fixed centre tube in 2 rubber bushings + per-side arm rotating about the bar
  axis; end angle solved exactly from the drop-link length (circle intersection in the YZ plane, solution above the arm).
  arb_story: bump 1 full width (bar only turns), bump 2 left wheel only (twist, right wheel tugged by COUPLE), corner roll
  2.5 deg, NO BAR 4.0 deg (example car). Real twist is only ~8 deg, invisible on a 13 mm bar: motion x2.5 (EX, said on screen),
  bar colour follows the twist, torsion particles run along the bar and force arrows sit on the bushings (after quantise).
  card_scale: text shows from 90 % of the land curve and the leave is 3 frames, else cards sit empty for ~0.5 s.
- Lessons: keep step cards out of the mechanism (top card y=400 for close views, mid card when the subject is at the top);
  gauge at lo y=404 so it never covers the chips; re-render only the frames whose camera keys changed, then recompose ALL
  frames (the palette is built from sample frames); data_main_*.json files are merged in sorted order (later chunk wins); a re-render chunk that starts at the same frame
  OVERWRITES the old json, so re-render whole chunks or delete the jsons and redo all (Workbench renders ~400 frames in ~1 min).
  Labels that depend on fast events (wheel hop) must use a time window, not the instant state, or they flicker.

Run (example)
```
pip install --break-system-packages bpy      # if import bpy fails
python3 scenes/m177_scene.py stills /tmp/st              # check framing first
python3 scenes/m177_scene.py main 0 403 /tmp/main        # split in chunks for parallel runs; writes data_main_*.json
python3 scenes/m177_scene.py xray 0 95 /tmp/xray         # small side-view pass for the car-in-the-world scene
python3 scenes/compose_m177.py /tmp/main /tmp/xray /tmp/comp 0,60,120   # test frames, then all (optionally a b range)
python3 scenes/audio_m177.py /tmp/a.wav <repo root>
ffmpeg -framerate 24 -i /tmp/comp/c%04d.png -i /tmp/a.wav -c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p \
  -af loudnorm=I=-15:TP=-1.5 -c:a aac -b:a 192k -shortest out.mp4
```

Structure that works (learned from the high-view pixel Shorts, rebuilt in PACAR's own look)
1. Frame 1 = hook card (question + concrete number subline). 2. Slow-mo ramp backbone: SLOW-MO 1/160 -> x2 -> ... -> REAL SPEED,
counter top-left, live value top-right (RPM / km/h / bar / A), small gauge bottom-right, sound ramps with it.
3. One idea per card (max ~6 big words + subline) and a chip row with the active phase. 4. Camera: close cutaway -> pull out ->
3/4 tilt -> fast push-in at the climax -> part in a car in the world (x-ray panel) with a fact line. 5. Last ~1.7 s = exactly
frame 0 (pixel wipe in) so the Short loops. Safe area: text y 250-1500, keep the right 140 px free.

Motion rules (Siamak, 2026-12-27; from the Motionmaxxing and Animation Principles skills). Curves are in `motion.py`.
They apply to cards, counters, labels, particles' accents and the camera. The MECHANISM keeps its exact kinematics: no squash,
no overshoot, no easing on real parts, and fixed parts never move. The pixel look, slow-mo ramp and loop above stay as they are.
- Arrive with `land`, leave with `leave`, never linear. Card in about 10 frames (24 fps), out about 8. Camera moves use `glide`.
- Before the push-in at the climax use `wind_up` (camera drifts back a touch first). `settle` once per video, on the climax card.
- Groups (chips, labels) start 2 frames apart with `stagger`; never everything at once.
- One thing to look at per moment: when a card lands, nothing else enters for 6 frames.
- Hold about 0.6 s of calm before REAL SPEED so the roar or the hit feels bigger; keep particles alive, so no frame is dead.
- Cut while things are moving, not after they stop. Show the thing first, then name it with the card.
- Text stays long enough to read: about 0.3 s per word, at least 1 s.
- Do not ease the last 1.7 s into something new: the loop end must still equal frame 0.

Checks before publishing: look at >= 6 frames (opening, each phase, climax, car scene, loop end); first and last frame identical;
every fixed part stays fixed; particle paths go where the real gas/oil/current goes.
