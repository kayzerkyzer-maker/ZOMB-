#!/usr/bin/env python3
import queue
import threading
import tkinter as tk
from tkinter import ttk

from tiktok_analyzer import analyze, human_number


BG = "#070914"
PANEL = "#101426"
CYAN = "#00eaff"
PURPLE = "#b05cff"
TEXT = "#e7ecff"
MUTED = "#9ca7c5"


class ZombiGui:
    def __init__(self, root):
        self.root = root
        self.root.title("ZOMBI | TikTok Analiz")
        self.root.geometry("760x700")
        self.root.minsize(560, 560)
        self.root.configure(bg=BG)
        self.results = queue.Queue()
        self.values = {}

        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Zombi.TEntry",
            fieldbackground=PANEL,
            foreground=CYAN,
            insertcolor=CYAN,
            bordercolor=PURPLE,
            padding=10,
        )

        title = tk.Label(
            root,
            text="ZOMBI",
            bg=BG,
            fg=CYAN,
            font=("Consolas", 34, "bold"),
        )
        title.pack(pady=(20, 2))
        tk.Label(
            root,
            text="TIKTOK PUBLIC PROFILE ANALYZER",
            bg=BG,
            fg=PURPLE,
            font=("Consolas", 10, "bold"),
        ).pack(pady=(0, 18))

        search = tk.Frame(root, bg=BG)
        search.pack(fill="x", padx=24)
        self.username = ttk.Entry(search, style="Zombi.TEntry", font=("Consolas", 12))
        self.username.pack(side="left", fill="x", expand=True)
        self.username.insert(0, "Kullanici adi (@ olmadan)")
        self.username.bind("<FocusIn>", self._clear_placeholder)
        self.button = tk.Button(
            search,
            text="ANALIZ ET",
            command=self.start_analysis,
            bg=PURPLE,
            fg="white",
            activebackground=CYAN,
            activeforeground=BG,
            relief="flat",
            font=("Consolas", 10, "bold"),
            padx=18,
            pady=11,
        )
        self.button.pack(side="left", padx=(10, 0))

        self.status = tk.Label(
            root,
            text="Yalnizca herkese acik TikTok profil verileri kullanilir.",
            bg=BG,
            fg=MUTED,
            font=("Consolas", 9),
            wraplength=690,
        )
        self.status.pack(pady=12)

        self.card = tk.Frame(root, bg=PANEL, highlightbackground=CYAN, highlightthickness=1)
        self.card.pack(fill="both", expand=True, padx=24, pady=(0, 16))
        fields = [
            ("Kullanici", "username"),
            ("Profil adi", "display_name"),
            ("Hesap acilis", "created_at"),
            ("Takipci", "followers"),
            ("Takip edilen", "following"),
            ("Gonderi sayisi", "posts"),
            ("Sayfadaki gonderi", "posts_in_page"),
            ("Son acik etkinlik", "latest_post"),
            ("Begeniler", "likes"),
            ("Bolge", "account_region"),
            ("Paylasim sinyali", "publishing_platform"),
            ("Giris platformu", "login_platform"),
            ("Ad degisikligi", "username_history"),
            ("Kaynak", "source"),
        ]
        for row, (label, key) in enumerate(fields):
            tk.Label(
                self.card,
                text=label.upper(),
                bg=PANEL,
                fg=PURPLE,
                font=("Consolas", 9, "bold"),
                anchor="w",
            ).grid(row=row, column=0, sticky="nw", padx=(14, 8), pady=5)
            value = tk.Label(
                self.card,
                text="—",
                bg=PANEL,
                fg=TEXT,
                font=("Consolas", 9),
                anchor="w",
                justify="left",
                wraplength=460,
            )
            value.grid(row=row, column=1, sticky="ew", padx=(4, 14), pady=5)
            self.values[key] = value
        self.card.columnconfigure(1, weight=1)

        tk.Label(
            root,
            text="IP logger, gizli oturum bilgisi veya cihaz takibi yapilmaz.",
            bg=BG,
            fg=MUTED,
            font=("Consolas", 8),
        ).pack(pady=(0, 14))
        self.root.after(100, self._poll_results)

    def _clear_placeholder(self, _event):
        if self.username.get() == "Kullanici adi (@ olmadan)":
            self.username.delete(0, tk.END)

    def start_analysis(self):
        username = self.username.get().strip()
        if not username or username == "Kullanici adi (@ olmadan)":
            self.status.configure(text="Bir TikTok kullanici adi girin.", fg="#ff6b95")
            return
        self.button.configure(state="disabled")
        self.status.configure(text="Profil okunuyor...", fg=CYAN)
        threading.Thread(target=self._analyze, args=(username,), daemon=True).start()

    def _analyze(self, username):
        try:
            self.results.put((True, analyze(username)))
        except (ValueError, RuntimeError, OSError) as error:
            self.results.put((False, str(error)))

    def _poll_results(self):
        try:
            success, result = self.results.get_nowait()
        except queue.Empty:
            self.root.after(100, self._poll_results)
            return

        self.button.configure(state="normal")
        if not success:
            self.status.configure(text="Analiz hatasi: " + result, fg="#ff6b95")
        else:
            self._show_profile(result)
            self.status.configure(text="@" + result["username"] + " icin analiz tamamlandi.", fg=CYAN)
        self.root.after(100, self._poll_results)

    def _show_profile(self, profile):
        self.values["username"].configure(text="@" + profile["username"])
        self.values["display_name"].configure(text=profile["display_name"] or "Bilinmiyor")
        self.values["created_at"].configure(text=profile["created_at"] or "Acik veride yok")
        self.values["followers"].configure(text=human_number(profile["followers"]))
        self.values["following"].configure(text=human_number(profile["following"]))
        self.values["posts"].configure(text=human_number(profile["posts"]))
        self.values["posts_in_page"].configure(text=human_number(profile["posts_in_page"]))
        self.values["latest_post"].configure(text=profile["latest_post"] or "Bulunamadi")
        self.values["likes"].configure(text=human_number(profile["likes"]))
        self.values["account_region"].configure(text=profile["account_region"])
        self.values["publishing_platform"].configure(text=profile["publishing_platform"])
        self.values["login_platform"].configure(text=profile["login_platform"])
        self.values["username_history"].configure(text=profile["username_history"])
        self.values["source"].configure(text=profile["source"])


def main():
    root = tk.Tk()
    ZombiGui(root)
    root.mainloop()


if __name__ == "__main__":
    main()
