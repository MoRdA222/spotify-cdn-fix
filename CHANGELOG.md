# Changelog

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
