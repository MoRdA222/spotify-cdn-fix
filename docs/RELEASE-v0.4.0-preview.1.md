# Windows routing preview.1 — DRAFT, not production ready

- Existing artwork extension 0.2.1 unchanged.
- Optional routing manager: strict VLESS TLS/REALITY import, process rule for Spotify.exe, local monitoring and explicit proxy geo check.
- Read-only Spicetify monitor; localhost compatibility must be checked in the actual Spotify client.
- Independent official Mihomo Windows x64 binary required. Not bundled. No macOS support for routing.
- No Kill Switch, no auto-start, no background service, no persisted VLESS profile. A clean exit removes the protected session directory. Unexpected termination may leave a plaintext session file in LocalAppData; remove it after confirming Mihomo stopped.
- Windows build/packaged self-test and mocked/unit tests do not prove TUN operation. Real VPN, DNS/IPv6, process attribution and network recovery must be tested before public release. Direct fallback is possible after a core crash.
- Region proxying does not guarantee Spotify Premium retention; comply with Spotify account-country requirements.

See [routing preview guide](https://github.com/MoRdA222/spotify-cdn-fix/blob/feature/spotify-routing/docs/ROUTING-PREVIEW.md).
