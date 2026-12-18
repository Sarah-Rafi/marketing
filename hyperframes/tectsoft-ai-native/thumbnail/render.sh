#!/bin/sh
# Render thumbnail.html -> cover-1080x1920.png (reel cover / LinkedIn vertical-video thumbnail) and its 4:5 centre,
# feed-1080x1350.png (a feed image post). Run from anywhere: sh thumbnail/render.sh
set -e
cd "$(dirname "$0")"
profile=$(mktemp -d)
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless --disable-gpu --hide-scrollbars \
  --user-data-dir="$profile" --allow-file-access-from-files --force-device-scale-factor=1 --window-size=1080,1920 \
  --virtual-time-budget=3000 --screenshot="$PWD/cover-1080x1920.png" "file://$PWD/thumbnail.html" >/dev/null 2>&1
rm -rf "$profile"
ffmpeg -v error -y -i cover-1080x1920.png -vf "crop=1080:1350:0:285" feed-1080x1350.png
echo "wrote cover-1080x1920.png feed-1080x1350.png"
