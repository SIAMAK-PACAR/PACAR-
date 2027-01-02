# Long film 1: Rostam, birth to the seven labours (9:07, 1920x1080)
NOT PUBLISHED. New format: needs Siamak's OK first.
Order of work (after kit/setup.sh): `script.py` lines -> `lvoice.py` voice + timing -> `../../kit/cues.py` captions -> `lstill.py out.jpg 4 64:1.9 ...` stills (line:seconds) -> `laudio.py` sound -> `lrender.py` picture (about 10 min) -> `lenc.sh` final file (about 13 min) -> `lthumb.py` cover. meta.json = title, description, chapters.
- `lpage.py` reuses the Shorts' scenes.js and widens them to 16:9 (world x -560..1640). `film.js` = new scenes (NEW), chapter cards (CH), camera per scene (CAM), captions.
- Anything drawn above y 300 (speech bubbles, maces, plates) needs the full view: CAM [[0,540,765,1275],...]. Look at a still of every scene.
- New in the story, not in any Short: lines 61-67, the king of Mazandaran who turns himself to stone. Sources: ganjoor.net/?p=1443, 1445; opening and end (Sohrab throws Rostam): ?p=1475.
