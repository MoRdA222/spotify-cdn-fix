# Spotify CDN Fix

Experimental Windows routing branch: [preview guide](docs/ROUTING-PREVIEW.md). Stable v0.3.0 remains unchanged; this branch is not production ready.

Unofficial Spicetify extension and graphical patch manager for missing Spotify artwork. Rewrites common HTTPS image URLs to alternate Spotify CDNs. No proxy, VPN, router or DNS changes, credentials or telemetry.

## Version and downloads

Installer v0.3.0; core v0.2.1. Based on preview.5, whose package builds and manual control test passed. Final packages are available in GitHub Releases. [Releases](https://github.com/MoRdA222/spotify-cdn-fix/releases) · [Русская инструкция](docs/README.ru.md)

| Platform | Package | Requirement |
| --- | --- | --- |
| Windows x64 | Spotify-CDN-Fix-0.3.0-Setup-x64.exe | Standard desktop Spotify, winget if Spicetify is absent |
| macOS Apple Silicon | Spotify-CDN-Fix-0.3.0-macos-arm64.dmg | Homebrew if Spicetify is absent |

Intel Mac and Microsoft Store Spotify are not supported by these packages. The EXE is a standalone patch manager, not an MSI. Packages have no trusted developer signature/notarization. Verify SHA256; do not disable system security.

## Windows installation

Download the EXE and its SHA256 file from Releases. Check with `Get-FileHash -Algorithm SHA256 .\Spotify-CDN-Fix-0.3.0-Setup-x64.exe` and compare with the published value. Start the official standard Spotify client at least once and sign in. Run CDN Fix as a normal user. Click Install / Repair and approve closure of Spotify if prompted. The installer may force-close remaining Spotify processes after consent. Open Spotify and check artwork. If Store Spotify is detected, remove that variant manually and install the standard client from spotify.com; no automatic Store removal.

## macOS: first launch and permissions

1. Download the matching DMG from [GitHub Releases](https://github.com/MoRdA222/spotify-cdn-fix/releases) (Apple Silicon: arm64 only; Intel is not supported by the packaged installer). If using an Actions artifact, extract the ZIP first. Verify the DMG against its accompanying SHA256 file (`shasum -a 256 -c <filename>.dmg.sha256`, substituting the actual filename), mount the DMG and copy Spotify CDN Fix to Applications. A matching checksum checks integrity, not developer identity.
2. Open Spotify CDN Fix from Applications as a normal user. The installer is not signed with a trusted Developer ID or notarized. If macOS only reports that the developer cannot be verified, and you have verified and trust this specific build, open System Settings → Privacy & Security → Security → Open Anyway, then confirm. If the button is missing, attempt to open the app again first. Do not override malware or damaged-app warnings. See [Apple's guidance](https://support.apple.com/en-us/102445).
3. Start the official Spotify desktop client at least once, sign in and quit with Cmd+Q. Homebrew must already be installed if Spicetify is absent. The installer installs Spicetify when needed.
4. Click Install / Repair. macOS may ask whether Spotify CDN Fix can update other applications, because Spicetify modifies Spotify's application files. Allow this specific request if you trust the installer. If access was denied, open System Settings → Privacy & Security → App Management and enable Spotify CDN Fix. For command-line installation, enable the terminal application actually used instead. Follow the operating system's instructions if it requires relaunching the app; then retry with Spotify closed.
5. Launch Spotify and inspect artwork with VPN off. Use Check CDN to distinguish original CDN failures from alternative endpoint availability. Configuration status alone does not prove runtime success. Use Open logs folder for local logs.

App Management is distinct from the permission to open an unnotarized app. It permits changes to other applications, not just Spotify. Full Disk Access, Accessibility, Screen Recording, Contacts, microphone, camera and broad System & App Protection Override are not required by this installer. Do not grant unrelated permissions, disable Gatekeeper or SIP, remove quarantine attributes, or use sudo to run the installer or Spicetify. If the requested permission is unclear or broader than App Management, stop and inspect the exact system prompt. You can revoke App Management access after successful installation; grant it again only if needed for repair/removal. New unsigned builds may prompt again.

Local logs are kept in `~/Library/Logs/SpotifyCDNFix`. They are not automatically uploaded and may contain usernames, local paths or third-party command output; review before sharing.

References: [Apple Privacy & Security settings](https://support.apple.com/en-us/guide/mac-help/mchl211c911f/mac).

## Usage and removal

Check CDN tests the original and both alternate image endpoints. Configuration status alone does not prove that the extension loaded. After a Spotify update, quit Spotify and use Install / Repair; if compatibility fails, update Spicetify and consult its official documentation. Remove extension disables only CDN Fix; Spicetify and other extensions remain. For full restoration use `spicetify restore` as a normal user. No background service or updater.

Windows logs: `%LOCALAPPDATA%\SpotifyCDNFix\logs`; macOS logs: `~/Library/Logs/SpotifyCDNFix`. Use Open logs folder. Each session has its own UTF-8 file; logs are local and retained until manually removed.

## CLI and development

From a local checkout, after quitting Spotify: macOS `bash scripts/install-macos.sh` or `bash scripts/uninstall-macos.sh`; Windows `powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\install-windows.ps1` or the corresponding uninstall script. Do not use elevated privileges. For diagnostics enable DevTools with `spicetify enable-devtools`, then manually enter `spotifyCdnFix.report()`. Node tests: `node --test tests/extension.test.cjs`; Python tests: `python -m unittest discover -s installer -p "test_*.py"`.

Only common DOM artwork URLs are rewritten; native requests, CSS stylesheets and early requests may not be covered. Counters represent events, not unique images. Alternate CDNs and Spotify/Spicetify compatibility may change. Not affiliated with Spotify or Spicetify. [Spicetify documentation](https://spicetify.app/docs/) · [Changelog](CHANGELOG.md).
