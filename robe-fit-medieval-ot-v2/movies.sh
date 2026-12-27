#!/usr/bin/env bash
set -eo pipefail
mkdir -p out/clips
for id in "${@:-01 02 03 04}"
do
  for k in $id
  do
    python src/reel.py "$k" | ffmpeg -v error -y -f rawvideo -video_size 640x768 -pixel_format rgb24 -framerate 24 -i - -an -threads 2 -c:v libx264 -crf 18 -pix_fmt yuv420p -movflags +faststart "out/clips/$k.mp4"
    ffprobe -v error -show_entries stream=codec_type,width,height,duration,nb_frames "out/clips/$k.mp4"
  done
done
