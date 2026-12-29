## v0.4.0-preview.2 (Windows, draft)

Preserve profile after errors; explicit clipboard and JSON import, optional expected SHA256, x64 verification, independent proxy diagnostics.

## v0.4.0-preview.1 (Windows, draft)

Optional VLESS routing experiment, local read-only monitor and Windows preview build. Real VPN and TUN acceptance tests pending; no Kill Switch.

# Changelog

## 0.3.0 (first stable installer)
- Promote tested preview.5 with no functional changes to core or patch scripts.
- Windows x64 and macOS Apple Silicon ARM64 only; local UTF-8 session logs, status, CDN diagnostics, install/repair and removal.
- Document permissions, prerequisites, limitations and normal-user operation.
- Publish verified EXE, DMG and SHA256 checksums after successful package builds. No trusted signing/notarization; no background updater.
- Core v0.2.1 unchanged.

## 0.3.0-preview.5 (release preparation)
- Limit packaged release targets to Windows x64 and macOS Apple Silicon arm64. No new Intel DMG.
- Translate the macOS running-Spotify safeguard into a clear Cmd+Q message for install and removal; retain manual closure.
- Record successful manual ARM64 preview.4 installation/removal/reinstallation and local log checks.
- Core v0.2.1 unchanged. New build pending.

## 0.3.0-preview.4 (desktop development)
- Integrate Windows preview.3 UI and persistent logs into macOS builds.
- Block elevated patch operations in GUI and platform scripts; clear progress after operations.
- Show macOS Spotify version and extension configuration; retain manual close on Mac.
- Build and validate native macOS ARM64, Intel and Windows x64 packages. No public release.
- Core v0.2.1 unchanged.

## 0.3.0-preview.3 (Windows development)
- Remove descriptive line and simplify footer.
- Store each installer session in a local UTF-8 log with timestamps; add Open logs folder button. Copy log still works. Log write failure is shown without blocking patching.
- Atomically allocate unique log filenames even when timestamps and process IDs match; add deterministic regression test.
- No core or install/uninstall changes. No log upload or automatic deletion.

## 0.3.0-preview.2 (Windows development)
- Confirmed close/force-stop for installation and removal; CLI still requires manual close unless explicitly opted in.
- Detect Microsoft Store, locate standard Spotify and check preferences before patching.
- UTF-8 PowerShell output, configuration status, launch and copy-log controls, improved styling and original icon.
- Windows-only preview build; core 0.2.1 unchanged.
- Preview.1 manual Windows installation/artwork/removal passed after migration from Store. Preview.2 requires live retest.

## 0.3.0-preview.1 (development)
- Graphical installer/repair, extension removal, CDN probe and local log.
- PyInstaller builds for macOS arm64/x64 DMG and Windows x64 EXE; SHA256 and packaged payload self-test.
- Keep core v0.2.1 unchanged. macOS core manual test passed; graphical installers not yet validated.
- Handle missing winget PATH refresh as failure instead of reporting success prematurely.

## 0.2.1 (development)
- Handle internal `spotify:image:<40-hex-id>` artwork URIs in src, srcset and inline styles, including observer recovery.
- Add nativeReplaced counter and five regression tests for internal URIs.
- macOS v0.2.0 manual testing showed HTTP 404 errors for internal image URIs. This change requires live retesting; encoded URLs and native network requests are not intercepted.

## 0.2.0 (development)
- Synchronous rewriting of common image src/srcset assignments.
- MutationObserver fallback with batched deduplication.
- Akamai primary, Fastly fallback for img error events.
- macOS and Windows install/uninstall scripts.
- Node regression tests and CI/release workflow.

## 0.1.0 (prototype)
- DOM observer, alternate CDN, image event counters.
- Manually validated on macOS: 376 replacements, 235 load events, zero fallback events and zero recorded fallback errors. These counters have different meanings and are not a success ratio.
