#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
[[ "$(uname -s)" == Darwin ]] || { echo "macOS only"; exit 1; }
[[ "$EUID" -ne 0 ]] || { echo "Do not run as administrator or root"; exit 1; }
if pgrep -x Spotify >/dev/null; then
  echo "Quit Spotify (Cmd+Q), then rerun this script."; exit 1
fi
app="${SPOTIFY_RESOURCES:-/Applications/Spotify.app/Contents/Resources}"
[[ -d "$app/Apps" ]] || { echo "Spotify not found: $app"; exit 1; }
prefs="$HOME/Library/Application Support/Spotify/prefs"
[[ -f "$prefs" ]] || { echo "Spotify preferences not found. Open Spotify, sign in, then retry."; exit 1; }
if ! command -v spicetify >/dev/null; then
  command -v brew >/dev/null || { echo "Install Homebrew first: https://brew.sh"; exit 1; }
  brew install spicetify-cli
fi
spicetify config spotify_path "$app"
spicetify config prefs_path "$prefs"
config="$(spicetify -c)"
ext="$(dirname "$config")/Extensions"
mkdir -p "$ext"
cp "$root/src/spotify-cdn-fix.js" "$ext/spotify-cdn-fix.js"
spicetify config extensions spotify-cdn-fix.js
if ! spicetify apply; then
  echo "Trying backup + apply (first install or updated Spotify)."
  spicetify backup apply
fi
echo "Installed. Open Spotify. If macOS denied access, allow the installer (or Terminal for CLI) in Privacy & Security > App Management, then retry."
