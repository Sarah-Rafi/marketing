#!/bin/sh
# Reference footage -> assets/video/footage.mp4: 1080x1920, no audio, red/coral accents -> TECTSOFT blue
# only on the motion-graphic shots (brain, CGI hands + tiles, chat screens, agent icons). Live footage keeps its colours.
# Shot cuts measured with ffmpeg scene detection (30 fps). Usage: sh scripts/footage.sh <reference.mp4>
set -e
cd "$(dirname "$0")/.."
SRC="${1:-$HOME/Downloads/SnapInsta.to_AQOoZQDplFFzqdu8RaUWWY07rwi5iyMwNUAfgiDKnxT1gtzFrXxaqzLLQrT3DXN1RSmUsk8L5qE8U2rZAG8eU9uN.mp4}"
GRAPHICS="between(t,0,18.32)+between(t,23.7,30.59)+between(t,31.93,44.92)+between(t,61.0,63.22)"
ffmpeg -v error -y -i "$SRC" -an \
  -vf "huesaturation=hue=-145:colors=r+m:strength=60:enable='$GRAPHICS',scale=1080:1920:flags=lanczos,setsar=1" \
  -c:v libx264 -crf 14 -preset slow -pix_fmt yuv420p -r 30 -movflags +faststart assets/video/footage.mp4
