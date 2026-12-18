#!/bin/sh
# Swap the reference's opening shot (frames 0-90) for our clip's 7-10 s, time-fitted (~1x) to fill exactly that slot.
# The robot shot, its caption and the music are the reference's own frames/audio, untouched.
set -e
cd "$(dirname "$0")/.."
python3 scripts/caption.py assets/caption.png
CUT=91          # reference frame where the robot shot starts (3.033 s at 30 fps)
T0=7; T1=10     # our clip's range, chosen by the user
K=$(echo "($T1 - $T0) / ($CUT / 30)" | bc -l)
echo "our clip ${T0}-${T1}s at ${K}x"
ffmpeg -v error -y -i assets/reference.mp4 -i assets/our-clip.mov -i assets/caption.png -filter_complex "
[1:v]trim=start=$T0:end=$T1,setpts=(PTS-STARTPTS)/$K,fps=30,trim=end_frame=$CUT,setsar=1[a0];
[a0][2:v]overlay=0:0,format=yuv420p[a];
[0:v]trim=start_frame=$CUT,setpts=PTS-STARTPTS,setsar=1,format=yuv420p[b];
[a][b]concat=n=2:v=1:a=0[v]" \
  -map "[v]" -map 0:a -c:v libx264 -crf 16 -preset slow -r 30 -c:a copy -movflags +faststart \
  tectsoft-ai-replace-job.mp4
