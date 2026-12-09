# Spotify CDN Fix

Unofficial Spicetify extension for missing Spotify artwork. Rewrites HTTPS image URLs from i.scdn.co to an alternative Spotify CDN. No proxy, VPN, router changes, credentials or telemetry.

## Status

v0.2.1 core was manually validated on macOS (277 rewritten attributes, 174 internal URI replacements, 116 load events, zero recorded fallback events/errors). Supported installer targets: Windows x64 and macOS Apple Silicon (arm64). Intel macOS is not a release target. Preview.4 built successfully on all three original targets; manual macOS ARM64 testing confirmed installation, artwork, CDN diagnostics, persistent per-session logs, extension removal and reinstallation. Windows GUI was manually tested on preview.3. Preview.5 retains the tested behavior, improves the macOS quit warning and drops Intel packaging; its build checks are pending.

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

## macOS: first launch and permissions

1. Download the matching DMG from this repository's Actions artifacts (Apple Silicon: arm64 only; Intel is not supported by the packaged installer). Extract the ZIP, verify the DMG against its accompanying SHA256 file (`shasum -a 256 -c <filename>.dmg.sha256`, substituting the actual filename), mount the DMG and copy Spotify CDN Fix to Applications. A matching checksum checks integrity, not developer identity.
2. Open Spotify CDN Fix from Applications as a normal user. The preview is not signed with a trusted Developer ID or notarized. If macOS only reports that the developer cannot be verified, and you have verified and trust this specific build, open System Settings → Privacy & Security → Security → Open Anyway, then confirm. If the button is missing, attempt to open the app again first. Do not override malware or damaged-app warnings. See [Apple's guidance](https://support.apple.com/en-us/102445).
3. Start the official Spotify desktop client at least once, sign in and quit with Cmd+Q. Homebrew must already be installed if Spicetify is absent. The installer installs Spicetify when needed.
4. Click Install / Repair. macOS may ask whether Spotify CDN Fix can update other applications, because Spicetify modifies Spotify's application files. Allow this specific request if you trust the installer. If access was denied, open System Settings → Privacy & Security → App Management and enable Spotify CDN Fix. For command-line installation, enable the terminal application actually used instead. Follow the operating system's instructions if it requires relaunching the app; then retry with Spotify closed.
5. Launch Spotify and inspect artwork with VPN off. Use Check CDN to distinguish original CDN failures from alternative endpoint availability. Configuration status alone does not prove runtime success. Use Open logs folder for local logs.

App Management is distinct from the permission to open an unnotarized app. It permits changes to other applications, not just Spotify. Full Disk Access, Accessibility, Screen Recording, Contacts, microphone, camera and broad System & App Protection Override are not required by this installer. Do not grant unrelated permissions, disable Gatekeeper or SIP, remove quarantine attributes, or use sudo to run the installer or Spicetify. If the requested permission is unclear or broader than App Management, stop and inspect the exact system prompt. You can revoke App Management access after successful installation; grant it again only if needed for repair/removal. New unsigned builds may prompt again.

Local logs are kept in `~/Library/Logs/SpotifyCDNFix`. They are not automatically uploaded and may contain usernames, local paths or third-party command output; review before sharing.

References: [Apple Privacy & Security settings](https://support.apple.com/en-us/guide/mac-help/mchl211c911f/mac).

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

Download the matching artifact from the [Desktop installer workflow](https://github.com/MoRdA222/spotify-cdn-fix/actions/workflows/installer.yml). Extract the Actions ZIP first. macOS: Apple Silicon (arm64) only; open the DMG and copy the app to Applications. Windows: run the x64 EXE. The executable is a graphical patch manager, not an MSI or system-wide installer. Both include Python/Tk and the core extension; Homebrew (macOS) or winget (Windows) must already be available if Spicetify is absent. Quit Spotify first. Install/repair, remove only the extension, or test three CDN image endpoints. No administrator privileges requested by this app; dependency installers may prompt independently. The builds are not notarized or signed with a trusted developer certificate; review the source and SHA256, use normal OS approval mechanisms only if you trust the build. Do not disable Gatekeeper, SIP, SmartScreen or antivirus. macOS App Management permission may need to be granted to the GUI rather than Terminal. No automatic background updater or public release yet. Test binaries are Actions artifacts, not GitHub Release assets.

## Windows preview.2
Preview.1 was manually tested with the standard Windows Spotify client: installation, artwork and removal worked. Preview.2 adds consent-based graceful closure (with forced termination if needed), Store/desktop preflight, UTF-8 PowerShell output, local status, launch/copy buttons and icon. Store removal is manual. Status describes default Spicetify configuration, not proof that Spotify has loaded the extension. Download from the [Windows preview workflow](https://github.com/MoRdA222/spotify-cdn-fix/actions/workflows/windows-preview.yml). This branch builds Windows only; macOS remains on preview.1 for now. Preview.2 requires live retesting.

## Windows preview.3
The installer now writes a separate UTF-8 log for each session to `%LOCALAPPDATA%\SpotifyCDNFix\logs`. Use **Open logs folder** to access files. Logs are local and retained until manually deleted; they may include local paths and dependency command output. No automatic upload. If a file cannot be written, the in-window log remains usable. Core 0.2.1 and patch scripts are unchanged.

## Desktop preview.4
Unified Windows/macOS preview based on preview.3. Prevents patching or launching Spotify as administrator/root, clears progress bar after operations, and shows macOS client/config status. macOS still requires manual Spotify closure and Homebrew if Spicetify is missing. macOS logs are in `~/Library/Logs/SpotifyCDNFix`; Windows logs are in `%LOCALAPPDATA%\SpotifyCDNFix\logs`. Builds verify native architecture and package payload. No public release until manual tests. Existing packages remain unsigned/unnotarized.

## Desktop preview.5
Release preparation: build only Windows x64 and macOS ARM64. No Intel DMG in future builds. Both macOS scripts retain the proven manual Cmd+Q safeguard, with a clear Russian GUI error for running Spotify. Manual ARM64 preview.4 logs confirmed removal at 20:52:21 and reinstallation at 20:53:27 (2026-12-09, +03:00); earlier attempts were correctly blocked while Spotify was open. Core v0.2.1 unchanged. New build and final release remain pending.
