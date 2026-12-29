# Routing preview for Windows x64

## Audit and design decisions

The baseline has a DOM artwork extension, Python/Tkinter frontend, PowerShell Spicetify install/uninstall, unit tests and standard release workflow. The existing artwork JS and macOS scripts are unchanged. This branch adds a separate opted-in TUN session and a read-only monitor. The stable workflow and v0.3.0 release are not modified. No Spotify credentials are requested or stored.

Mihomo API, VLESS, TUN and inbound configuration are based on https://wiki.metacubex.one/en/config/ and https://wiki.metacubex.one/en/api/. Check the selected version's actual schema. Only a validated subset of links is accepted; unsupported transport and unknown parameters are rejected, not silently stripped. TCP/TLS, TCP/REALITY, WS/TLS, gRPC/TLS are candidates for live testing. No TLS certificate bypass. Process-only rule intentionally does not proxy the Spotify website or other processes. If process identification fails, DIRECT may be used. TUN changes system routes and may conflict with other VPNs; DIRECT does not mean the system routing table is untouched.

## Setup
1. Install/repair the CDN patch with Spotify closed, running the installer as standard user. This also installs a read-only Spicetify extension and generates a scoped monitor token.
2. Obtain an official Windows x64 core from https://github.com/MetaCubeX/mihomo/releases, verify its release integrity and extract it to a trusted location. The manager computes the extracted EXE SHA256 automatically. Optionally enter an expected hash from a trusted source (not the ZIP). Without that comparison, the binary is not authenticated. Never run a random downloaded executable as admin. A checksum alone does not authenticate its publisher.
3. Quit Spotify and disconnect other TUN/VPN clients. Open Routing from the installer, choose verified EXE and paste VLESS locally or import JSON. Only one supported VLESS node/outbound is imported; supplied routing, DNS and listeners are ignored. Format validation is local and does not test network connectivity. The profile remains visible only when explicitly revealed and stays in memory until the routing window closes. Select Start, review UAC. The core config is tested before elevation. Only the core is elevated; its console remains visible.
4. Wait for core API, then explicitly test geo/latency. The geo check sends a HTTPS request through an authenticated diagnostic inbound to ipinfo.io, which sees the proxy exit IP. The delay check uses gstatic.com. Neither is periodic. Start Spotify and observe connections. Country is a geo estimate and last manual test, not a continual measurement.
5. Click the Spotify top-bar monitor button to inspect the cached status. If CORS/CSP/Spicetify prevents local access, use the desktop manager instead. No changes are made to browser security policy.
6. Quit Spotify, stop the core using Ctrl+C in its console and wait for manager cleanup. The manager does not automatically restart after failure. If it crashes, stop the core manually; remove its routing-* session folder after verifying no process is using it. Check network restoration.

## Security
The core API binds only loopback on a fresh port with a random secret; the authenticated diagnostics inbound is separate. No core credential is passed to Spotify, logs or GitHub. The bridge only returns filtered counters and requires loopback Host, exact XPUI origin and scoped token; no POST/control endpoint. This is not protection from malicious software already running as the same user, or other malicious Spicetify code. No telemetry. Session config contains plaintext VLESS data, restricted to current Windows user and SYSTEM using icacls; it is deleted on clean core exit. No saved profiles, no auto-start, no broad firewall changes. Privileged core must come from trusted source. No Kill Switch claim: crash, process misclassification, existing connections, DNS and IPv6 bypass remain test gates.

## Licensing
No main-branch LICENSE file was present during audit; owner must clarify distribution license. The existing dependency chain includes Spicetify and PyInstaller. Mihomo is used as a separate user-supplied executable, not redistributed or linked by this preview. Review exact upstream tag's LICENSE, dependency notices and corresponding-source obligations before any bundling; do not assume the current main LICENSE applies to earlier binaries. The official upstream licensing information is at https://github.com/MetaCubeX/mihomo . No upstream binaries or secrets are committed.

## Manual acceptance gate (Windows)
- Check EXE SHA256 and launch normally, existing CDN fix install/repair/removal and regressions.
- Import a synthetic and then actual TLS/REALITY profile without logging it; verify UAC denial and invalid hash fail safely.
- Check geo SG, open Spotify, confirm process matched/proxy chain; verify a non-Spotify process uses DIRECT.
- Check connection paths independently with Windows network tracing (including DNS and IPv6), TCP/UDP, resume from sleep, Spotify update, reconnect. Do not assume the core's view covers bypass traffic.
- Stop core, check recovery of system routes, cleanup, no orphan process or secret. Crash test with Spotify closed; direct fallback remains possible.
- Check actual Spicetify topbar and localhost bridge auth. Check alternative direct access does not bypass restrictions. No stable release until owner validates on real Windows and the intended provider.
