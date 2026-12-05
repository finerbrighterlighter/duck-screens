#!/bin/sh
# Usage: ./shoot.sh MODE T [WxH]  -> shots/MODE-T.png  (headless Chromium, frozen frame at time T)
cd "$(dirname "$0")"
size=${3:-1920,1080}
chromium --headless=new --disable-gpu --hide-scrollbars --window-size="$size" --virtual-time-budget=3000 \
  --screenshot="shots/$1-$2.png" "file://$PWD/preview/index.html?mode=$1&t=$2&clean=1" >/dev/null 2>&1
echo "shots/$1-$2.png"
