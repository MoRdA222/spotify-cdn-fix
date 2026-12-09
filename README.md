# Spotify CDN Fix

Unofficial Spicetify extension for missing Spotify artwork. Rewrites HTTPS image URLs from i.scdn.co to an alternative Spotify CDN. No proxy, VPN, router changes, credentials or telemetry.

## Status

v0.2.1 core was manually validated on macOS (277 rewritten attributes, 174 internal URI replacements, 116 load events, zero recorded fallback events/errors). The v0.3.0-preview.1 graphical installer is experimental. Windows and packaged installers still require live validation.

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

## Graphical installer preview

Download the matching artifact from the [Desktop installer workflow](https://github.com/MoRdA222/spotify-cdn-fix/actions/workflows/installer.yml). Extract the Actions ZIP first. macOS: choose arm64 (Apple Silicon) or x64 (Intel), open the DMG and copy the app to Applications. Windows: run the x64 EXE. The executable is a graphical patch manager, not an MSI or system-wide installer. Both include Python/Tk and the core extension; Homebrew (macOS) or winget (Windows) must already be available if Spicetify is absent. Quit Spotify first. Install/repair, remove only the extension, or test three CDN image endpoints. No administrator privileges requested by this app; dependency installers may prompt independently. The builds are not notarized or signed with a trusted developer certificate; review the source and SHA256, use normal OS approval mechanisms only if you trust the build. Do not disable Gatekeeper, SIP, SmartScreen or antivirus. macOS App Management permission may need to be granted to the GUI rather than Terminal. No automatic background updater or public release yet. Test binaries are Actions artifacts, not GitHub Release assets.

## Windows preview.2
Preview.1 was manually tested with the standard Windows Spotify client: installation, artwork and removal worked. Preview.2 adds consent-based graceful closure (with forced termination if needed), Store/desktop preflight, UTF-8 PowerShell output, local status, launch/copy buttons and icon. Store removal is manual. Status describes default Spicetify configuration, not proof that Spotify has loaded the extension. Download from the [Windows preview workflow](https://github.com/MoRdA222/spotify-cdn-fix/actions/workflows/windows-preview.yml). This branch builds Windows only; macOS remains on preview.1 for now. Preview.2 requires live retesting.

## Windows preview.3
The installer now writes a separate UTF-8 log for each session to `%LOCALAPPDATA%\SpotifyCDNFix\logs`. Use **Open logs folder** to access files. Logs are local and retained until manually deleted; they may include local paths and dependency command output. No automatic upload. If a file cannot be written, the in-window log remains usable. Core 0.2.1 and patch scripts are unchanged.

## Desktop preview.4
Unified Windows/macOS preview based on preview.3. Prevents patching or launching Spotify as administrator/root, clears progress bar after operations, and shows macOS client/config status. macOS still requires manual Spotify closure and Homebrew if Spicetify is missing. macOS logs are in `~/Library/Logs/SpotifyCDNFix`; Windows logs are in `%LOCALAPPDATA%\SpotifyCDNFix\logs`. Builds verify native architecture and package payload. No public release until manual tests. Existing packages remain unsigned/unnotarized.
