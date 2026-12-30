cd "$(dirname "$0")"; N=$(python3 -c "import json;print(int(json.load(open('cues.json'))['dur']*30))"); H=$((N/2))
python3 comp.py v 0 $H a.mp4 & python3 comp.py v $H $N b.mp4 & wait
printf "file a.mp4\nfile b.mp4\n" > l.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i l.txt -i mix.wav -map 0:v -map 1:a -c:v copy -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 48000 -c:a aac -b:a 160k -movflags +faststart -shortest ../../videos/ep03.mp4 && rm a.mp4 b.mp4 l.txt && echo OK > built
