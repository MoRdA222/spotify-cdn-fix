// Preview: read-only; never has access to VLESS credentials or the Mihomo control API.
(() => {
    "use strict";
    const token = "__ROUTING_MONITOR_TOKEN__";
    if (!/^[a-f0-9]{64}$/.test(token)) return;
    const wait = setInterval(() => {
        if (!window.Spicetify?.Topbar?.Button || !window.Spicetify?.PopupModal) return;
        clearInterval(wait);
        new Spicetify.Topbar.Button("Spotify Routing", "info", async () => {
            const panel = document.createElement("div");
            panel.style.whiteSpace = "pre-line";
            panel.textContent = "Checking local monitor…";
            Spicetify.PopupModal.display({title: "Spotify Routing (preview)", content: panel});
            try {
                const response = await fetch("http://127.0.0.1:18766/status", {
                    headers: {Authorization: "Bearer " + token},
                    cache: "no-store", credentials: "omit", redirect: "error",
                    signal: AbortSignal.timeout(3000)
                });
                if (!response.ok) throw new Error("Unavailable");
                const s = await response.json();
                panel.textContent = !s.running ? "Core API not available. Open the routing manager." :
                    "Core API: available\nTUN configuration: " + (s.tun_reported ? "enabled" : "unknown") +
                    "\nExit country: " + (s.country || "not checked") +
                    "\nLast latency: " + (s.delay ?? "not checked") + " ms" +
                    "\nObserved Spotify proxy connections: " + (s.proxied || 0) +
                    "\nObserved other routes: " + (s.other_route || 0) +
                    "\nActive proxied bytes: ↓ " + (s.received || 0) + " / ↑ " + (s.sent || 0) +
                    "\nKill Switch: not implemented. Absence of direct connections is not proof of no leaks.";
            } catch {
                panel.textContent = "Monitor unavailable. Open Spotify CDN Fix → Spotify Routing. Spotify may block localhost access.";
            }
        });
    }, 1000);
})();
