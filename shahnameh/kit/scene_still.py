"""python3 ../../kit/scene_still.py 3:1.2,4 7:0.5 -> stills by scene:seconds (same t as in scenes.js)"""
import json,subprocess,sys
L=json.load(open('build/timing.json'))['lines'];S=[l['start']-.28 if l['i'] else 0 for l in L]
ts=[S[int(a.split(':')[0])]+float(b) for a in sys.argv[1:] for b in a.split(':')[1].split(',')]
subprocess.call([sys.executable,__file__.replace('scene_still','still')]+[str(x) for x in ts])
