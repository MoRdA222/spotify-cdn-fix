(() => {
    "use strict";
    if (window.spotifyCdnFix) return;
    const VERSION = "0.1.0";
    const PRIMARY = "image-cdn-ak.spotifycdn.com";
    const FALLBACK = "image-cdn-fa.spotifycdn.com";
    const stats = { version: VERSION, replaced: 0, fallback: 0, loaded: 0, errors: 0 };
    const selector = "img, source, [style]";
    const attributes = ["src", "srcset", "style"];
    function rewrite(element) {
        for (const attr of attributes) {
            const value = element.getAttribute(attr);
            if (!value) continue;
            const updated = value.replace(/https:\/\/i\.scdn\.co\//gi, "https://" + PRIMARY + "/");
            if (updated !== value) {
                element.setAttribute(attr, updated);
                stats.replaced++;
                console.debug("[CDN-FIX] Replaced:", updated);
            }
        }
    }
    function scan(node) {
        if (node.nodeType !== 1) return;
        if (node.matches(selector)) rewrite(node);
        node.querySelectorAll(selector).forEach(rewrite);
    }
    const observer = new MutationObserver(mutations => {
        for (const mutation of mutations) {
            if (mutation.type === "attributes") rewrite(mutation.target);
            else mutation.addedNodes.forEach(scan);
        }
    });
    observer.observe(document.documentElement, {
        childList: true, subtree: true, attributes: true, attributeFilter: attributes
    });
    document.addEventListener("error", event => {
        const img = event.target;
        if (!(img instanceof HTMLImageElement)) return;
        const url = img.currentSrc || img.src;
        if (url.startsWith("https://" + PRIMARY + "/")) {
            img.removeAttribute("srcset");
            img.src = url.replace(PRIMARY, FALLBACK);
            stats.fallback++;
        } else if (url.startsWith("https://" + FALLBACK + "/")) stats.errors++;
    }, true);
    document.addEventListener("load", event => {
        const img = event.target;
        if (!(img instanceof HTMLImageElement)) return;
        const url = img.currentSrc || img.src;
        if (url.startsWith("https://" + PRIMARY + "/") || url.startsWith("https://" + FALLBACK + "/")) stats.loaded++;
    }, true);
    window.spotifyCdnFix = { stats, report: () => console.table(stats), rescan: () => scan(document.documentElement) };
    scan(document.documentElement);
    console.info("[CDN-FIX] Version " + VERSION + " loaded");
})();
