# Windows routing preview.2 — experimental

- VLESS URL and JSON import (single supported Mihomo node or Xray VLESS outbound; supplied routing/DNS/listeners are not applied).
- Paste button, format check, show/hide and clear. The profile remains in memory after startup errors; it is cleared when the routing window closes.
- Automatic x64 PE and SHA256 calculation. Optional expected EXE SHA256, not the archive checksum. Approving UAC without a trusted comparison does not authenticate the binary.
- Explicit startup stage errors and independent latency/exit-country diagnostics. The existing CDN fix remains unchanged.
- Mihomo still requires an official independently supplied binary. No automatic restart, saved profile, Kill Switch, or confirmed leak protection. Real provider and Spotify runtime testing are pending.
- See [guide](https://github.com/MoRdA222/spotify-cdn-fix/blob/feature/spotify-routing/docs/ROUTING-PREVIEW.md).
