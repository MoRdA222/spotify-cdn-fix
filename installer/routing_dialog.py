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
        self.window.title("Spotify Routing — preview.2")
        self.window.geometry("740x700")
        self.window.minsize(690, 660)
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
        self.selected_digest = ""
        self.digest = tk.StringVar(value="EXE не выбран.")
        self.status = tk.StringVar(value="Не подключено. Kill Switch отсутствует.")
        self.diagnostic = tk.StringVar(value="Проверка подключения ещё не выполнялась.")
        self.profile_info = tk.StringVar(value="Вставьте ссылку или импортируйте JSON.")
        frame = ttk.Frame(self.window, padding=18)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Spotify Routing", style="Title.TLabel").pack(anchor="w")
        ttk.Label(frame, text="Экспериментальный TUN: Spotify.exe → VLESS; остальное → DIRECT.",
                  wraplength=680).pack(anchor="w", pady=8)
        ttk.Label(frame, text="Официальный Mihomo EXE (Windows x64)").pack(anchor="w")
        row = ttk.Frame(frame)
        row.pack(fill="x")
        ttk.Entry(row, textvariable=self.exe, state="readonly").pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="Выбрать", command=self.select).pack(side="right")
        ttk.Label(frame, textvariable=self.digest, wraplength=680).pack(anchor="w", pady=(5, 0))
        ttk.Label(frame, text="Ожидаемый SHA256 EXE (необязательно; только из доверенного источника)").pack(anchor="w", pady=(7, 0))
        hash_entry = ttk.Entry(frame, textvariable=self.sha)
        hash_entry.pack(fill="x")
        self._bind_paste(hash_entry, self.sha)
        ttk.Label(frame, text="VLESS TLS / REALITY или JSON (Mihomo / Xray)").pack(anchor="w", pady=(12, 0))
        self.entry = ttk.Entry(frame, textvariable=self.link, show="•")
        self.entry.pack(fill="x")
        self._bind_paste(self.entry, self.link)
        row = ttk.Frame(frame)
        row.pack(fill="x", pady=(5, 0))
        ttk.Button(row, text="Вставить", command=lambda: self.paste(self.link)).pack(side="left")
        ttk.Button(row, text="Импорт JSON", command=self.import_json).pack(side="left", padx=4)
        self.show = ttk.Button(row, text="Показать", command=self.toggle_show)
        self.show.pack(side="left", padx=4)
        ttk.Button(row, text="Очистить", command=self.clear_profile).pack(side="left")
        ttk.Button(row, text="Проверить формат", command=self.validate_profile).pack(side="right")
        ttk.Label(frame, textvariable=self.profile_info, wraplength=680).pack(anchor="w", pady=(5, 0))
        self.connect = ttk.Button(frame, text="Запустить Mihomo (UAC)", command=self.start)
        self.connect.pack(fill="x", pady=8)
        self.geo = ttk.Button(frame, text="Проверить задержку и страну через ipinfo.io", command=self.check_geo)
        self.geo.pack(fill="x")
        ttk.Label(frame, textvariable=self.status, wraplength=680).pack(anchor="w", pady=(8, 3))
        ttk.Label(frame, textvariable=self.diagnostic, wraplength=680).pack(anchor="w", pady=(3, 8))
        ttk.Label(frame, text="Чтобы отключить: завершите Spotify и нажмите Ctrl+C в окне Mihomo. "
                  "При обрыве трафик может перейти на DIRECT. Не используйте другой TUN/VPN одновременно. "
                  "Профиль хранится в памяти до закрытия этого окна.",
                  wraplength=680).pack(anchor="w")
        try:
            token = (Path(os.environ["LOCALAPPDATA"]) / "SpotifyCDNFix" / "routing-monitor.token").read_text().strip()
            self.bridge = serve(token, lambda: self.snapshot)
            threading.Thread(target=self.bridge.serve_forever, daemon=True).start()
        except (OSError, ValueError):
            self.diagnostic.set("Монитор в Spotify недоступен. Проверки в этом окне работают независимо.")
        self.window.after(300, self.poll)

    def _bind_paste(self, entry, variable):
        # Physical Windows V key works independently of the active keyboard layout.
        def control(event):
            if event.keycode == 86 or event.keysym.lower() == "v":
                self.paste(variable)
                return "break"
        entry.bind("<Control-KeyPress>", control)
        entry.bind("<Shift-Insert>", lambda event: (self.paste(variable), "break")[1])
        entry.bind("<<Paste>>", lambda event: (self.paste(variable), "break")[1])

    def paste(self, variable):
        if self.session or self.busy:
            return
        try:
            value = self.window.clipboard_get().strip()
            if len(value) > 262144:
                raise ValueError()
            variable.set(value)
            if variable is self.link:
                self.validate_profile()
        except (tk.TclError, ValueError):
            self.profile_info.set("Буфер обмена пуст или содержит слишком много данных.")

    def import_json(self):
        if self.session or self.busy:
            return
        name = filedialog.askopenfilename(parent=self.window, filetypes=[("JSON", "*.json"), ("All files", "*.*")])
        if name:
            try:
                with Path(name).open("r", encoding="utf-8-sig") as handle:
                    value = handle.read(262145)
                routing.parse_profile(value)
                self.link.set(value.strip())
                self.profile_info.set("JSON импортирован. Используется только VLESS-узел; маршруты остаются нашими.")
            except routing.ProfileError as exc:
                self.profile_info.set(str(exc))
            except (OSError, UnicodeError):
                self.profile_info.set("Не удалось прочитать JSON-файл.")

    def toggle_show(self):
        visible = self.entry.cget("show") == ""
        self.entry.configure(show="•" if visible else "")
        self.show.configure(text="Показать" if visible else "Скрыть")

    def clear_profile(self):
        if not self.session and not self.busy:
            self.link.set("")
            self.profile_info.set("Профиль очищен.")

    def validate_profile(self):
        try:
            proxy = routing.parse_profile(self.link.get())
            self.profile_info.set("Формат принят: VLESS / " + proxy["network"].upper() +
                                  (" / REALITY" if "reality-opts" in proxy else " / TLS") +
                                  ". Это не проверка подключения.")
            return True
        except routing.ProfileError as exc:
            self.profile_info.set(str(exc))
            return False

    def select(self):
        if self.session or self.busy:
            return
        name = filedialog.askopenfilename(parent=self.window, filetypes=[("Mihomo executable", "*.exe")])
        if name:
            try:
                actual = routing.executable_digest(name)
                self.exe.set(name)
                self.selected_digest = actual
                self.digest.set("SHA256 выбранного EXE: " + actual)
            except routing.StartError as exc:
                self.exe.set("")
                self.selected_digest = ""
                self.digest.set(str(exc))

    def start(self):
        if self.session or self.busy:
            return
        if not self.exe.get():
            self.status.set("Выберите официальный Windows x64 Mihomo EXE.")
            return
        if not self.validate_profile():
            self.status.set("Профиль не принят. Исправьте формат; введённые данные сохранены.")
            return
        expected = self.sha.get().strip()
        if not messagebox.askyesno("TUN preview",
                "Mihomo получит права администратора. Убедитесь, что EXE из доверенного источника. "
                + ("Ожидаемый SHA256 будет проверен. " if expected else "Официальный SHA256 не введён; происхождение EXE не подтверждено. ")
                + "Закройте Spotify и отключите другие VPN. Kill Switch не реализован. Продолжить?",
                parent=self.window):
            return
        self.busy = True
        self.status.set("Проверяем профиль и конфигурацию Mihomo…")
        self.diagnostic.set("Ожидаем запуска.")
        profile, exe = self.link.get(), self.exe.get()
        check_hash = expected or self.selected_digest
        # Keep profile in memory so a failed launch can be retried. Never log it.
        def launch():
            session = None
            try:
                session = routing.Session(profile)
                session.start(exe, check_hash)
                self.events.put(("start", session))
            except Exception as exc:
                cleanup_failed = False
                if session:
                    try:
                        session.cleanup()
                    except Exception:
                        cleanup_failed = True
                safe = str(exc) if isinstance(exc, (routing.ProfileError, routing.StartError)) else "Неожиданная ошибка подготовки сеанса."
                if cleanup_failed:
                    safe += " Не удалось удалить временный каталог сеанса."
                self.events.put(("start_error", safe))
        threading.Thread(target=launch, daemon=True).start()

    def check_geo(self):
        if not self.session or self.busy:
            return
        self.busy = True
        self.diagnostic.set("Проверяем доступность прокси и выходной IP…")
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
                if kind == "start":
                    self.session = value
                    self.next_poll = 0
                    self.status.set("Ядро запущено. Ожидаем локальный API.")
                    self.diagnostic.set("Профиль сохранён в поле. Проверьте подключение перед запуском Spotify.")
                elif kind == "start_error":
                    self.status.set("Ошибка запуска: " + value)
                    self.diagnostic.set("Ссылка/JSON не очищены; можно повторить попытку.")
                elif kind == "geo":
                    if value is not None:
                        geo = f"Страна: {value.get('country') or 'не определена'}; IP: {value.get('ip') or '—'}; задержка: {value.get('delay') or '—'} мс."
                        self.diagnostic.set(geo + " " + " ".join(value.get("errors", [])))
                    else:
                        self.diagnostic.set("Проверка прокси не выполнена.")
                else:
                    self.snapshot = value or {"running": False}
                    if value:
                        self.status.set(f"API: OK | TUN (конфиг): {value['tun_reported']} | "
                                        f"страна: {value.get('country') or 'не проверена'}; ping: {value.get('delay') or '—'} мс\n"
                                        f"Spotify через прокси: {value['proxied']}; иной маршрут: {value['other_route']}\n"
                                        f"Активные соединения: ↓ {value['received']} B / ↑ {value['sent']} B")
                    else:
                        self.status.set("Локальный API недоступен. Маршрутизация не подтверждена.")
        except queue.Empty:
            pass
        if self.session and not self.busy:
            if not self.session.active():
                try:
                    self.session.cleanup()
                except OSError:
                    self.status.set("Процесс завершён; удалите оставшийся каталог сеанса вручную.")
                else:
                    self.status.set("Mihomo завершён. Проверьте сеть и сообщения в консоли Mihomo.")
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
        self.link.set("")
        if self.bridge:
            self.bridge.shutdown()
            self.bridge.server_close()
        self.window.destroy()
