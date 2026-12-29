"""Windows-only user-facing opt-in preview. Core is not bundled or auto-installed."""
import os
import queue
import threading
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import routing
from routing_bridge import serve

class RoutingDialog:
    def __init__(self, parent):
        self.parent = parent
        self.window = tk.Toplevel(parent)
        self.window.title("Spotify Routing — preview.1")
        self.window.geometry("660x560")
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        self.session = None
        self.snapshot = {"running": False}
        self.events = queue.Queue()
        self.busy = False
        self.next_poll = 0
        self.bridge = None
        self.exe = tk.StringVar()
        self.link = tk.StringVar()
        self.sha = tk.StringVar()
        self.status = tk.StringVar(value="Не подключено. Kill Switch отсутствует.")
        frame = ttk.Frame(self.window, padding=18)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Spotify Routing", style="Title.TLabel").pack(anchor="w")
        ttk.Label(frame, text="Экспериментальный TUN: только Spotify.exe → VLESS; остальное → DIRECT.",
                  wraplength=610).pack(anchor="w", pady=8)
        ttk.Label(frame, text="Официальный Mihomo EXE (проверьте источник и контрольную сумму)").pack(anchor="w")
        row = ttk.Frame(frame)
        row.pack(fill="x")
        ttk.Entry(row, textvariable=self.exe, state="readonly").pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="Выбрать", command=self.select).pack(side="right")
        ttk.Label(frame, text="SHA256 распакованного EXE (сверьте доверенным источником)").pack(anchor="w", pady=(7, 0))
        ttk.Entry(frame, textvariable=self.sha).pack(fill="x")
        ttk.Label(frame, text="VLESS TLS / REALITY").pack(anchor="w", pady=(12, 0))
        ttk.Entry(frame, textvariable=self.link, show="•").pack(fill="x")
        self.connect = ttk.Button(frame, text="Запустить Mihomo (UAC)", command=self.start)
        self.connect.pack(fill="x", pady=8)
        self.geo = ttk.Button(frame, text="Проверить задержку и страну через ipinfo.io", command=self.check_geo)
        self.geo.pack(fill="x")
        ttk.Label(frame, textvariable=self.status, wraplength=610).pack(anchor="w", pady=10)
        ttk.Label(frame, text="Чтобы отключить: завершите воспроизведение и нажмите Ctrl+C в окне Mihomo. "
                  "При аварийной остановке Spotify может перейти на прямое подключение. "
                  "Не используйте одновременно другой TUN/VPN. Профиль не сохраняется между сеансами.",
                  wraplength=610).pack(anchor="w")
        try:
            token = (Path(os.environ["LOCALAPPDATA"]) / "SpotifyCDNFix" / "routing-monitor.token").read_text().strip()
            self.bridge = serve(token, lambda: self.snapshot)
            threading.Thread(target=self.bridge.serve_forever, daemon=True).start()
        except (OSError, ValueError):
            self.status.set("Монитор Spotify недоступен. При необходимости установите расширение повторно.")
        self.window.after(300, self.poll)

    def select(self):
        if self.session or self.busy:
            return
        name = filedialog.askopenfilename(parent=self.window, filetypes=[("Mihomo executable", "*.exe")])
        if name:
            self.exe.set(name)

    def start(self):
        if self.session or self.busy:
            return
        if not self.exe.get():
            messagebox.showwarning("Mihomo", "Выберите проверенный EXE.", parent=self.window)
            return
        if not messagebox.askyesno("TUN preview",
                "Mihomo получит права администратора и изменит маршруты Windows на время сеанса. "
                "Сначала закройте Spotify и отключите другие VPN. Kill Switch не реализован. Продолжить?",
                parent=self.window):
            return
        try:
            self.session = routing.Session(self.link.get().strip())
            self.link.set("")
            self.session.start(self.exe.get(), self.sha.get().strip())
            self.status.set("Ядро запущено; ожидаем API. Запускайте Spotify только после проверки.")
        except Exception:
            if self.session:
                try:
                    self.session.cleanup()
                except Exception:
                    pass
            self.session = None
            self.status.set("Не удалось запустить: проверьте профиль, права и выбранный EXE.")
        self.link.set("")

    def check_geo(self):
        if not self.session or self.busy:
            return
        self.busy = True
        self._work("geo", self.session.check_geo)

    def _work(self, kind, fn):
        def run():
            try:
                self.events.put((kind, fn()))
            except Exception:
                self.events.put((kind, None))
        threading.Thread(target=run, daemon=True).start()

    def poll(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                self.busy = False
                self.next_poll = time.monotonic() + 2
                if kind == "geo":
                    self.status.set(("Страна: " + value["country"] + "; задержка: " + str(value["delay"]) + " мс")
                                    if value else "Проверка прокси не выполнена.")
                else:
                    self.snapshot = value or {"running": False}
                    if value:
                        self.status.set(f"API: OK | TUN (конфиг): {value['tun_reported']} | "
                                        f"страна: {value.get('country') or 'не проверена'}; ping: {value.get('delay') or '—'} мс\n"
                                        f"Spotify через прокси: {value['proxied']}; иной маршрут: {value['other_route']}\n"
                                        f"Активные соединения: ↓ {value['received']} B / ↑ {value['sent']} B")
                    else:
                        self.status.set("API недоступен. Маршрутизация не подтверждена.")
        except queue.Empty:
            pass
        if self.session and not self.busy:
            if not self.session.active():
                try:
                    self.session.cleanup()
                except OSError:
                    self.status.set("Процесс завершён; удалите оставшийся каталог сеанса вручную.")
                else:
                    self.status.set("Mihomo завершён. Маршрутизация отключена; проверьте сеть.")
                self.session = None
                self.snapshot = {"running": False}
            elif time.monotonic() >= self.next_poll:
                self.busy = True
                self._work("status", self.session.status)
        self.connect.configure(state="disabled" if self.session or self.busy else "normal")
        self.geo.configure(state="normal" if self.session and not self.busy else "disabled")
        self.window.after(300, self.poll)

    def close(self):
        if self.session or self.busy:
            messagebox.showinfo("Сеанс активен", "Завершите Mihomo через Ctrl+C и дождитесь обновления статуса.", parent=self.window)
            return
        if self.bridge:
            self.bridge.shutdown()
            self.bridge.server_close()
        self.window.destroy()
