#!/bin/zsh
# join the rendered clips with the mix -> 4K master and a 1080p copy
cd "$(dirname "$0")/../.."; set -e; : > video/list2.txt
for s in x_canopy x_lake x_tall creep giants horn x_falls dive arch x_storm stalk roar chase end; do echo "file 'clips/$s.mp4'" >> video/list2.txt; done
L=$(ffprobe -v error -show_entries format=duration -of csv=p=0 video/mix2_f.wav)
C="-color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart"
F="fade=t=in:st=0:d=0.25,fade=t=out:st=$((L-0.65)):d=0.6,format=yuv420p"
ffmpeg -v error -y -f concat -safe 0 -i video/list2.txt -i video/mix2_f.wav -vf "$F" -c:v h264_videotoolbox -profile:v high -b:v 62M -maxrate 80M -g 60 -r 60 ${=C} -c:a aac -b:a 320k -shortest video/before-names-v2-4k60.mp4
ffmpeg -v error -y -i video/before-names-v2-4k60.mp4 -vf "scale=1920:1080:flags=lanczos" -c:v libx264 -preset medium -crf 17 -maxrate 24M -bufsize 40M -g 60 ${=C} -c:a copy video/before-names-v2-1080p60.mp4
ls -la video/*.mp4
