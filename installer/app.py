"""A small graphical front end for the existing, user-reviewed CLI installers."""
import platform
import os
import subprocess
import queue
import re
import sys
import threading
import tkinter as tk
import webbrowser
from tkinter import ttk, messagebox
import backend
from session_log import SessionLog

class App:
    def __init__(self, root):
        self.root = root
        self.events = queue.Queue()
        self.busy = False
        self.routing_dialog = None
        self.session_log = None
        self.log_failure = None
        try:
            self.session_log = SessionLog()
        except OSError as exc:
            self.log_failure = str(exc)
        root.title("Spotify CDN Fix")
        root.geometry("740x690")
        root.minsize(650, 600)
        if platform.system() == "Windows":
            try:
                root.iconbitmap(str(backend.ROOT / "assets" / "installer.ico"))
            except tk.TclError:
                pass
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.configure(bg="#141414")
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("TFrame", background="#141414")
        style.configure("TLabel", background="#141414", foreground="#eeeeee", font=("TkDefaultFont", 11))
        style.configure("Title.TLabel", font=("TkDefaultFont", 23, "bold"))
        style.configure("Muted.TLabel", foreground="#a9a9a9")
        style.configure("Accent.TButton", background="#1ed760", foreground="#101010",
                        font=("TkDefaultFont", 12, "bold"), padding=12)
        style.map("Accent.TButton", background=[("disabled", "#444444"), ("active", "#46e481")])
        style.configure("TButton", background="#303030", foreground="#eeeeee", padding=10)
        style.map("TButton", background=[("disabled", "#242424"), ("active", "#454545")],
                  foreground=[("disabled", "#888888")])
        style.configure("Accent.TButton", background="#1ed760", foreground="#101010",
                        font=("TkDefaultFont", 12, "bold"), padding=12)
        style.configure("Horizontal.TProgressbar", background="#1ed760", troughcolor="#303030")
        frame = ttk.Frame(root, padding=24)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Spotify CDN Fix", style="Title.TLabel").pack(anchor="w")
        ttk.Label(frame, text=f"Установщик {backend.VERSION}  •  ядро {backend.CORE_VERSION}",
                  style="Muted.TLabel").pack(anchor="w", pady=(3, 13))
        self.deps = tk.StringVar(value="Проверка окружения…")
        ttk.Label(frame, textvariable=self.deps, wraplength=650, style="Muted.TLabel").pack(anchor="w", pady=(9, 12))
        self.install = ttk.Button(frame, text="Установить / восстановить", style="Accent.TButton",
                                  command=lambda: self.start("install"))
        self.install.pack(fill="x", pady=(0, 8))
        row = ttk.Frame(frame)
        row.pack(fill="x")
        self.remove = ttk.Button(row, text="Удалить расширение", command=lambda: self.start("uninstall"))
        self.remove.pack(side="left", fill="x", expand=True, padx=(0, 4))
        self.check = ttk.Button(row, text="Проверить CDN", command=lambda: self.start("diagnose"))
        self.check.pack(side="left", fill="x", expand=True, padx=(4, 0))
        tools = ttk.Frame(frame)
        tools.pack(fill="x", pady=(8, 0))
        self.launch = ttk.Button(tools, text="Запустить Spotify", command=lambda: self.start("launch"))
        self.launch.pack(side="left", expand=True, fill="x", padx=(0, 4))
        self.refresh = ttk.Button(tools, text="Обновить статус", command=lambda: self.start("refresh"))
        self.refresh.pack(side="left", expand=True, fill="x", padx=4)
        self.copy = ttk.Button(tools, text="Копировать журнал", command=self.copy_log)
        self.copy.pack(side="left", expand=True, fill="x", padx=(4, 0))
        links = ttk.Frame(frame)
        links.pack(fill="x", pady=(6, 0))
        if platform.system() == "Windows":
            ttk.Button(links, text="Скачать обычный Spotify с официального сайта",
                       command=lambda: webbrowser.open("https://www.spotify.com/download/windows/")).pack(side="left")
        ttk.Button(links, text="Открыть папку журналов",
                   command=self.open_logs).pack(side="right")
        self.buttons = [self.install, self.remove, self.check, self.launch, self.refresh]
        if platform.system() == "Windows":
            self.routing_button = ttk.Button(frame, text="Spotify Routing (preview)", command=self.open_routing)
            self.routing_button.pack(fill="x", pady=(8, 0))
            self.buttons.append(self.routing_button)
        self.status = tk.StringVar(value="Готово. Выберите действие.")
        ttk.Label(frame, textvariable=self.status, wraplength=590).pack(anchor="w", pady=(12, 7))
        self.progress = ttk.Progressbar(frame, mode="determinate", maximum=100, value=0)
        self.progress.pack(fill="x", pady=(0, 9))
        log_frame = ttk.Frame(frame)
        log_frame.pack(fill="both", expand=True)
        self.log = tk.Text(log_frame, height=10, bg="#222222", fg="#eeeeee", insertbackground="#eeeeee",
                           relief="flat", padx=9, pady=9, wrap="word", state="disabled")
        scroll = ttk.Scrollbar(log_frame, orient="vertical", command=self.log.yview)
        self.log.configure(yscrollcommand=scroll.set)
        self.log.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        ttk.Label(frame, text="Неофициальный инструмент.",
                  style="Muted.TLabel", wraplength=590).pack(anchor="w", pady=(9, 0))
        if self.session_log:
            self.append("Файл журнала: " + str(self.session_log.path))
            self.append("Установщик " + backend.VERSION + " / ядро " + backend.CORE_VERSION)
        else:
            self.append("Журнал не сохраняется в файл: " + (self.log_failure or "неизвестная ошибка"))
        root.after(80, self.poll)
        root.after(100, lambda: self.start("refresh"))

    def open_routing(self):
        try:
            backend.assert_standard_user()
        except RuntimeError as exc:
            messagebox.showwarning("Routing", str(exc), parent=self.root)
            return
        if self.routing_dialog and self.routing_dialog.window.winfo_exists():
            self.routing_dialog.window.lift()
            return
        from routing_dialog import RoutingDialog
        self.routing_dialog = RoutingDialog(self.root)

    def open_logs(self):
        try:
            from session_log import log_directory
            directory = log_directory()
            directory.mkdir(parents=True, exist_ok=True)
            if platform.system() == "Windows":
                os.startfile(str(directory))
            elif platform.system() == "Darwin":
                subprocess.run(["/usr/bin/open", str(directory)], check=True)
            else:
                raise RuntimeError("Неподдерживаемая ОС")
        except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
            messagebox.showerror("Не удалось открыть папку", str(exc), parent=self.root)

    def copy_log(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(self.log.get("1.0", "end-1c"))
        self.status.set("Журнал скопирован.")

    def append(self, line):
        line = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", str(line))
        if self.session_log:
            try:
                self.session_log.append(line)
            except OSError as exc:
                self.session_log = None
                line += "\nЖурнал больше не сохраняется в файл: " + str(exc)
        self.log.configure(state="normal")
        self.log.insert("end", line + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def start(self, action):
        if self.busy:
            return
        if action in ("install", "uninstall") and self.routing_dialog and self.routing_dialog.window.winfo_exists():
            messagebox.showinfo("Routing", "Закройте окно Routing перед изменением расширений.", parent=self.root)
            return
        if action in ("install", "uninstall", "launch"):
            try:
                backend.assert_standard_user()
            except (OSError, RuntimeError) as exc:
                self.status.set(str(exc))
                self.append(str(exc))
                messagebox.showwarning("Требуются обычные права", str(exc), parent=self.root)
                return
        if action in ("install", "uninstall"):
            prompt = ("Установить Spicetify при необходимости и применить исправление?"
                      if action == "install" else
                      "Удалить только CDN Fix, сохранив Spicetify и другие расширения?")
            if platform.system() == "Windows":
                prompt += ("\n\nЕсли Spotify открыт, он будет закрыт. "
                           "Если обычное завершение не сработает, процессы будут остановлены принудительно. "
                           "Воспроизведение прервётся.")
            else:
                prompt += "\n\nПеред продолжением полностью закройте Spotify."
            if not messagebox.askyesno("Подтверждение", prompt, parent=self.root):
                return
        self.busy = True
        for button in self.buttons:
            button.state(["disabled"])
        self.status.set("Выполняется операция…")
        self.progress.configure(mode="indeterminate", value=0)
        self.progress.start(12)
        self.append(f"\n=== {action} ===")
        threading.Thread(target=self.worker, args=(action,), daemon=True).start()

    def worker(self, action):
        emit = lambda line: self.events.put(("log", line))
        try:
            if action == "refresh":
                self.events.put(("state", backend.status_lines()))
                self.events.put(("done", "Статус обновлён."))
            elif action == "launch":
                backend.open_spotify()
                try:
                    self.events.put(("state", backend.status_lines()))
                except Exception as exc:
                    emit("Не удалось обновить статус: " + str(exc))
                self.events.put(("done", "Команда запуска Spotify отправлена."))
            elif action == "diagnose":
                results = []
                for host in backend.HOSTS:
                    ok, detail = backend.probe(host)
                    results.append(ok)
                    emit(f"{host}: {'OK' if ok else 'FAIL'} — {detail}")
                self.events.put(("done", "Диагностика завершена. " +
                                 ("Есть доступный альтернативный CDN." if any(results[1:]) else
                                  "Альтернативные CDN недоступны.")))
            else:
                backend.run_action(action, emit, close_spotify=platform.system() == "Windows")
                try:
                    self.events.put(("state", backend.status_lines()))
                except Exception as exc:
                    emit("Не удалось обновить статус: " + str(exc))
                self.events.put(("done", "Операция завершена. Запустите Spotify и проверьте результат."))
        except Exception as exc:
            self.events.put(("error", str(exc)))

    def poll(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "log":
                    self.append(value)
                elif kind == "state":
                    self.deps.set(value)
                else:
                    self.busy = False
                    self.progress.stop()
                    self.progress.configure(mode="determinate", value=0)
                    for button in self.buttons:
                        button.state(["!disabled"])
                    self.status.set(value if kind == "done" else "Ошибка. Подробности в журнале.")
                    self.append(value)
                    if kind == "error":
                        hint = ("\nЕсли macOS запретила запись, проверьте «Конфиденциальность и безопасность → "
                                "Управление приложениями», затем перезапустите установщик."
                                if platform.system() == "Darwin" else "")
                        messagebox.showerror("Операция не выполнена", value + hint, parent=self.root)
        except queue.Empty:
            pass
        self.root.after(80, self.poll)

    def close(self):
        if self.routing_dialog and self.routing_dialog.window.winfo_exists():
            self.routing_dialog.close()
            if self.routing_dialog.window.winfo_exists():
                return
        if self.busy:
            messagebox.showinfo("Выполняется операция", "Дождитесь окончания операции, чтобы не прервать запись файлов.",
                                parent=self.root)
        else:
            self.root.destroy()

def main():
    if "--self-test" in sys.argv:
        if platform.system() == "Windows":
            import routing_dialog  # Ensure bundled routing dependencies load.
        icon_ok = platform.system() != "Windows" or (backend.ROOT / "assets/installer.ico").is_file()
        return 0 if backend.payload_ok() and icon_ok and tk.TkVersion >= 8.6 else 1
    root = tk.Tk()
    App(root)
    root.mainloop()
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
