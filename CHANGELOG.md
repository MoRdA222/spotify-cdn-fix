# Changelog

## 0.2.0 (development)
- Synchronous rewriting of common image src/srcset assignments.
- MutationObserver fallback with batched deduplication.
- Akamai primary, Fastly fallback for img error events.
- macOS and Windows install/uninstall scripts.
- Node regression tests and CI/release workflow.

## 0.1.0 (prototype)
- DOM observer, alternate CDN, image event counters.
- Manually validated on macOS: 376 replacements, 235 load events, zero fallback events and zero recorded fallback errors. These counters have different meanings and are not a success ratio.
