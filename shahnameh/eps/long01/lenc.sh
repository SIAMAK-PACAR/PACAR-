set -e
C="-c:v libx264 -preset slow -tune animation -b:v 1290k -maxrate 5000k -bufsize 10000k -g 90 -passlogfile build/pass -pix_fmt yuv420p"
ffmpeg -y -loglevel error -i build/v.mp4 $C -pass 1 -an -f mp4 /dev/null
ffmpeg -y -loglevel error -i build/v.mp4 -i build/mix.wav -map 0:v -map 1:a $C -pass 2 -c:a aac -b:a 128k -movflags +faststart -shortest build/o.t.mp4
mv build/o.t.mp4 build/shahnameh-rostam-full.mp4; echo OK
