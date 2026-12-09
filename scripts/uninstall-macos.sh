#!/usr/bin/env bash
set -euo pipefail
[[ "$(uname -s)" == Darwin ]] || { echo "macOS only"; exit 1; }
[[ "$EUID" -ne 0 ]] || { echo "Do not run as administrator or root"; exit 1; }
if ! command -v spicetify >/dev/null; then echo "Spicetify not installed. Nothing to remove."; exit 0; fi
if pgrep -x Spotify >/dev/null; then echo "Quit Spotify (Cmd+Q) first."; exit 1; fi
config="$(spicetify -c)"
spicetify config extensions spotify-cdn-fix.js-
spicetify apply
rm -f "$(dirname "$config")/Extensions/spotify-cdn-fix.js"
echo "CDN Fix removed; other extensions and Spicetify retained."
