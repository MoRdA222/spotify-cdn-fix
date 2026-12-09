(() => {
    "use strict";
    if (window.spotifyCdnFix) return;
    const VERSION = "0.2.1";
    const PRIMARY = "image-cdn-ak.spotifycdn.com";
    const FALLBACK = "image-cdn-fa.spotifycdn.com";
    const ORIGINAL = /https:\/\/i\.scdn\.co(?=\/image\/)/gi;
    // Spotify internal image URIs contain a 40-character hex artwork identifier.
    const INTERNAL = /(^|[\s("',])spotify:image:([0-9a-f]{40})(?=$|[\s)"',])/gi;
    const stats = { version: VERSION, replaced: 0, nativeReplaced: 0, fallback: 0, loaded: 0, errors: 0 };
    const seenErrors = new WeakMap();
    const selector = "img, source, [style]";
    const attributes = ["src", "srcset", "style"];
    function rewrite(value) {
        if (typeof value !== "string") return value;
        const next = value.replace(ORIGINAL, "https://" + PRIMARY)
            .replace(INTERNAL, (_, prefix, id) => {
                stats.nativeReplaced++;
                return prefix + "https://" + PRIMARY + "/image/" + id;
            });
        if (next !== value) stats.replaced++;
        return next;
    }
    function patchProperty(proto, name) {
        if (!proto) return;
        const descriptor = Object.getOwnPropertyDescriptor(proto, name);
        if (!descriptor || !descriptor.set || !descriptor.configurable) return;
        Object.defineProperty(proto, name, {
            ...descriptor,
            set(value) { return descriptor.set.call(this, rewrite(value)); }
        });
    }
    // Rewrite common image assignments synchronously, before the browser starts a request.
    patchProperty(HTMLImageElement.prototype, "src");
    patchProperty(HTMLImageElement.prototype, "srcset");
    if (typeof HTMLSourceElement !== "undefined") {
        patchProperty(HTMLSourceElement.prototype, "srcset");
    }
    const originalSetAttribute = Element.prototype.setAttribute;
    Element.prototype.setAttribute = function (name, value) {
        const attr = typeof name === "string" ? name.toLowerCase() : "";
        if (attr === "style" ||
            ((this.tagName === "IMG" || this.tagName === "SOURCE") &&
                (attr === "src" || attr === "srcset"))) {
            value = rewrite(value);
        }
        return originalSetAttribute.call(this, name, value);
    };
    // React and CSS can also update through paths that bypass the hooks above.
    function fixElement(element) {
        if (!element.matches(selector)) return;
        for (const attr of attributes) {
            const value = element.getAttribute(attr);
            if (!value) continue;
            const next = rewrite(value);
            if (next !== value) originalSetAttribute.call(element, attr, next);
        }
    }
    function scan(node) {
        if (node.nodeType !== 1) return;
        fixElement(node);
        node.querySelectorAll(selector).forEach(fixElement);
    }
    const observer = new MutationObserver(records => {
        const added = new Set(), changed = new Set();
        for (const record of records) {
            if (record.type === "attributes") changed.add(record.target);
            else record.addedNodes.forEach(node => { if (node.nodeType === 1) added.add(node); });
        }
        for (const node of added) {
            let parent = node.parentElement;
            while (parent && !added.has(parent)) parent = parent.parentElement;
            if (!parent) scan(node);
        }
        for (const node of changed) fixElement(node);
    });
    observer.observe(document.documentElement, {
        subtree: true, childList: true, attributes: true, attributeFilter: attributes
    });
    function imageUrl(img) {
        try {
            const u = new URL(img.currentSrc || img.src);
            if (u.protocol === "https:" && u.pathname.startsWith("/image/")) return u;
        } catch {}
        return null;
    }
    document.addEventListener("error", event => {
        const img = event.target;
        if (!(img instanceof HTMLImageElement)) return;
        const url = imageUrl(img);
        if (!url || ![PRIMARY, FALLBACK].includes(url.hostname)) return;
        if (seenErrors.get(img) === url.href) return;
        seenErrors.set(img, url.href);
        if (url.hostname === PRIMARY) {
            url.hostname = FALLBACK;
            img.removeAttribute("srcset");
            img.src = url.href;
            stats.fallback++;
        } else stats.errors++;
    }, true);
    document.addEventListener("load", event => {
        const img = event.target;
        if (!(img instanceof HTMLImageElement)) return;
        const url = imageUrl(img);
        if (url && [PRIMARY, FALLBACK].includes(url.hostname)) {
            seenErrors.delete(img);
            stats.loaded++;
        }
    }, true);
    window.spotifyCdnFix = {
        stats,
        report: () => console.table({ ...stats }),
        rescan: () => scan(document.documentElement)
    };
    scan(document.documentElement);
    console.info("[CDN-FIX] Version " + VERSION + " loaded");
})();
