#!/usr/bin/env bash
set -euo pipefail
if pgrep -x Spotify >/dev/null; then echo "Quit Spotify (Cmd+Q) first."; exit 1; fi
config="$(spicetify -c)"
spicetify config extensions spotify-cdn-fix.js-
spicetify apply
rm -f "$(dirname "$config")/Extensions/spotify-cdn-fix.js"
echo "CDN Fix removed; other extensions and Spicetify retained."
