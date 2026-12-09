# Spotify CDN Fix

Unofficial Spicetify extension for missing Spotify artwork. Rewrites HTTPS image URLs from i.scdn.co to an alternative Spotify CDN. No proxy, VPN, router changes, credentials or telemetry.

## Status

v0.1.0 prototype was manually tested on macOS. v0.2.0 is under development; real Spotify validation on both operating systems is required. Windows is not yet manually tested.

## Install from a local checkout

Requires the desktop Spotify application and Spicetify (the scripts can install it via Homebrew or winget). Start Spotify at least once, then quit it fully. Use the standard Spotify installer, not Microsoft Store. Review scripts before running. Private repository access is required.

macOS:
```sh
bash scripts/install-macos.sh
```

If macOS denies writing to the application, allow your terminal under System Settings > Privacy & Security > App Management, reopen it and retry. Do not disable SIP or run Spicetify with sudo.

Windows (PowerShell):
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\install-windows.ps1
```

Open Spotify and test unfamiliar albums with VPN off. If desired, enable diagnostics with `spicetify enable-devtools`, open DevTools (Cmd+Option+I / Ctrl+Shift+I) and type `spotifyCdnFix.report()` manually.

## Repair after Spotify updates
Close Spotify and run `spicetify backup apply` (if version mismatch persists, upgrade Spicetify first and follow its official troubleshooting guide). There is no background updater.

## Uninstall
Close Spotify. macOS: `bash scripts/uninstall-macos.sh`. Windows: `powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\uninstall-windows.ps1`. Other extensions are retained. For full removal of all Spicetify modifications, use `spicetify restore`.

## Limitations
Only common DOM artwork URLs are rewritten. Native requests, CSS stylesheets, early requests and picture source fallback may not be covered. Counters represent events, not unique images. No guarantee that alternative endpoints stay available. Spotify updates may break modifications. Not affiliated with Spotify or Spicetify.

## Development
Node 20+; run `node --test tests/*.test.cjs`. No dependencies.

[Русская инструкция](docs/README.ru.md) · [Spicetify docs](https://spicetify.app/docs/)
