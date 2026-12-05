#!/bin/sh
# Copy the preview to a Mac over ssh and open it in a new Safari tab (it never closes open windows).
# Usage: ./push_mac.sh HOST [url-query]   e.g. ./push_mac.sh my-mac "set=classic"
# On the Mac the saver goes to ~/Screensaver/duck_saver.
host=${1:?usage: ./push_mac.sh HOST [url-query]}
query=${2:-}
cd "$(dirname "$0")"
timeout 60 ssh -o BatchMode=yes "$host" 'mkdir -p ~/Screensaver/duck_saver' &&
timeout 120 rsync -a --delete preview/ "$host:Screensaver/duck_saver/preview/" &&
timeout 15 ssh -o BatchMode=yes "$host" "open -a Safari \"file://\$HOME/Screensaver/duck_saver/preview/index.html${query:+?$query}\"" &&
echo "pushed to $host:~/Screensaver/duck_saver"
