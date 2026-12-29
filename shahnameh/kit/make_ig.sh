#!/bin/sh
# Instagram version of a finished episode: sh kit/make_ig.sh NN   (run in shahnameh/)
# Instagram rejected videos/ep01.mp4 on 2026-12-29 (H.264 level 5.0, 0.3 Mbit/s, keyframe only every 8 s), so Reels get this version.
mkdir -p videos_ig
ffmpeg -y -loglevel error -i videos/ep$1.mp4 -c:v libx264 -preset medium -profile:v high -level:v 4.0 -b:v 1500k -maxrate 3000k -bufsize 4000k \
 -g 60 -keyint_min 30 -flags +cgop -pix_fmt yuv420p -r 30 -c:a aac -b:a 128k -ar 48000 -movflags +faststart videos_ig/ep$1.mp4
