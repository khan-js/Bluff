#!/usr/bin/env python3
"""
Bluff - a small, clean GUI for showing a "Playing <game>" status on Discord.

Install:   pip install customtkinter pypresence
Run:       python bluff.py
Build exe: pip install pyinstaller && pyinstaller --onefile --noconsole --icon assets/icon.ico --add-data "assets/icon.ico;assets" --collect-all customtkinter --name Bluff bluff.py

Uses Discord's public list of detectable games, so you can search and pick one.
The Discord desktop app must be running.
"""
import json
import queue
import sys
import threading
import time
import urllib.request
from pathlib import Path

import customtkinter as ctk
from pypresence import Presence
from pypresence.exceptions import DiscordNotFound, InvalidID, PipeClosed

DETECTABLE_URL = "https://discord.com/api/v10/applications/detectable"
APP_DIR = Path.home() / ".bluff"
CACHE_FILE = APP_DIR / "games.json"
CONFIG_FILE = APP_DIR / "config.json"


def resource_path(rel):
    """Locate bundled files both from source and inside a PyInstaller exe."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return str(base / rel)

PINNED = ["Minecraft", "Fortnite", "VALORANT", "League of Legends", "Counter-Strike 2",
          "Apex Legends", "Overwatch 2", "Rocket League", "Grand Theft Auto V", "Elden Ring"]

# Palette
BG, PANEL, CARD, FIELD = "#1a1b1e", "#232428", "#2b2d31", "#1e1f22"
ACCENT, ACCENT_H = "#5865f2", "#4752c4"
GREEN, GREEN_H = "#23a559", "#1a8745"
RED, RED_H = "#da373c", "#a12828"
TEXT, MUTED = "#f2f3f5", "#949ba4"


# --------------------------------------------------------------------------- data
def load_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def save_json(path, data):
    try:
        APP_DIR.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")
    except Exception:
        pass


def fetch_games():
    req = urllib.request.Request(DETECTABLE_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        raw = json.load(r)
    seen, games = set(), []
    for g in raw:
        gid, name = g.get("id"), g.get("name")
        if gid and name and gid not in seen:
            seen.add(gid)
            games.append({"id": gid, "name": name})
    games.sort(key=lambda g: g["name"].lower())
    return games


# --------------------------------------------------------------------------- presence worker
class PresenceWorker(threading.Thread):
    """Owns the Discord connection in one thread so the UI never blocks."""

    def __init__(self, events):
        super().__init__(daemon=True)
        self.cmds, self.events = queue.Queue(), events
        self.rpc, self.client_id = None, None

    def send(self, cmd, **kw):
        self.cmds.put((cmd, kw))

    def run(self):
        while True:
            cmd, kw = self.cmds.get()
            try:
                if cmd == "start":
                    self._start(**kw)
                    self.events.put(("started", ""))
                elif cmd == "stop":
                    self._close()
                    self.events.put(("stopped", ""))
                elif cmd == "quit":
                    self._close()
                    return
            except DiscordNotFound:
                self._close()
                self.events.put(("error", "Discord isn't running. Open the desktop app first."))
            except InvalidID:
                self._close()
                self.events.put(("error", "Discord rejected that Application ID."))
            except PipeClosed:
                self._close()
                self.events.put(("error", "Lost connection to Discord."))
            except Exception as e:  # noqa: BLE001
                self._close()
                self.events.put(("error", str(e)[:120]))

    def _start(self, client_id, details, state, start):
        if self.rpc is None or self.client_id != client_id:
            self._close()
            self.rpc = Presence(client_id)
            self.rpc.connect()
            self.client_id = client_id
        self.rpc.update(details=details or None, state=state or None, start=start)

    def _close(self):
        if self.rpc:
            try:
                self.rpc.clear()
                self.rpc.close()
            except Exception:
                pass
        self.rpc, self.client_id = None, None


# --------------------------------------------------------------------------- UI
class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        self.title("Bluff")
        self.geometry("880x580")
        self.minsize(780, 520)
        self.configure(fg_color=BG)

        self.games, self.selected, self.running = [], None, False
        self.start_ts, self.row_buttons = None, []
        self.events = queue.Queue()
        self.worker = PresenceWorker(self.events)
        self.worker.start()

        self._build()
        self._load_games()
        self._restore()
        self.after(100, self._poll)
        self.after(1000, self._tick)
        self.after(250, self._set_icon)  # CustomTkinter sets its own icon first
        self.protocol("WM_DELETE_WINDOW", self._close)

    def _set_icon(self):
        try:
            self.iconbitmap(resource_path("assets/icon.ico"))
        except Exception:
            pass  # non-Windows platforms or missing icon: keep the default

    # ---- layout
    def _build(self):
        self.grid_columnconfigure(0, weight=0, minsize=310)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Left: game picker
        left = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=14)
        left.grid(row=0, column=0, sticky="nsew", padx=(16, 8), pady=16)
        left.grid_rowconfigure(2, weight=1)
        left.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(left, text="Choose a game", font=("Segoe UI", 18, "bold"),
                     text_color=TEXT).grid(row=0, column=0, sticky="w", padx=18, pady=(16, 8))
        self.search = ctk.StringVar()
        self.search.trace_add("write", lambda *_: self._render_list())
        ctk.CTkEntry(left, textvariable=self.search, placeholder_text="Search games…", height=38,
                     fg_color=FIELD, border_width=0, corner_radius=10).grid(
            row=1, column=0, sticky="ew", padx=14, pady=(0, 8))
        self.list = ctk.CTkScrollableFrame(left, fg_color="transparent")
        self.list.grid(row=2, column=0, sticky="nsew", padx=6, pady=(0, 6))
        self.list_note = ctk.CTkLabel(left, text="Loading games…", text_color=MUTED, font=("Segoe UI", 11))
        self.list_note.grid(row=3, column=0, sticky="w", padx=18, pady=(0, 12))

        # Right: preview + controls
        right = ctk.CTkFrame(self, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 16), pady=16)
        right.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(right, text="Preview", font=("Segoe UI", 18, "bold"), text_color=TEXT).grid(
            row=0, column=0, sticky="w", pady=(2, 8))

        card = ctk.CTkFrame(right, fg_color=CARD, corner_radius=14)
        card.grid(row=1, column=0, sticky="ew")
        card.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(card, text="PLAYING A GAME", font=("Segoe UI", 10, "bold"),
                     text_color=MUTED).grid(row=0, column=0, columnspan=2, sticky="w", padx=18, pady=(14, 8))
        self.avatar = ctk.CTkLabel(card, text="?", width=76, height=76, corner_radius=14, fg_color=ACCENT,
                                   font=("Segoe UI", 30, "bold"), text_color="white")
        self.avatar.grid(row=1, column=0, rowspan=4, padx=(18, 14), pady=(0, 16))
        self.p_name = ctk.CTkLabel(card, text="Select a game", font=("Segoe UI", 16, "bold"),
                                   text_color=TEXT, anchor="w")
        self.p_name.grid(row=1, column=1, sticky="ew", padx=(0, 18))
        self.p_details = ctk.CTkLabel(card, text="", text_color=MUTED, anchor="w", font=("Segoe UI", 12))
        self.p_details.grid(row=2, column=1, sticky="ew", padx=(0, 18))
        self.p_state = ctk.CTkLabel(card, text="", text_color=MUTED, anchor="w", font=("Segoe UI", 12))
        self.p_state.grid(row=3, column=1, sticky="ew", padx=(0, 18))
        self.p_time = ctk.CTkLabel(card, text="", text_color=GREEN, anchor="w", font=("Segoe UI", 12, "bold"))
        self.p_time.grid(row=4, column=1, sticky="ew", padx=(0, 18), pady=(0, 16))

        # Form
        form = ctk.CTkFrame(right, fg_color=PANEL, corner_radius=14)
        form.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        form.grid_columnconfigure((0, 1), weight=1)

        self.details = ctk.StringVar()
        self.state_text = ctk.StringVar()
        self.minutes = ctk.StringVar(value="0")
        self.custom_id = ctk.StringVar()
        for v in (self.details, self.state_text, self.minutes):
            v.trace_add("write", lambda *_: self._refresh_preview())

        self._field(form, "Details", self.details, "e.g. Ranked match", 0, 0)
        self._field(form, "State", self.state_text, "e.g. In a party (2 of 4)", 0, 1)
        self._field(form, "Played for (minutes)", self.minutes, "0 = just started", 1, 0)
        self._field(form, "Custom Application ID (optional)", self.custom_id, "overrides selection", 1, 1)

        # Actions
        self.btn = ctk.CTkButton(right, text="Start status", height=46, corner_radius=12,
                                 font=("Segoe UI", 14, "bold"), fg_color=GREEN, hover_color=GREEN_H,
                                 command=self._toggle)
        self.btn.grid(row=3, column=0, sticky="ew", pady=(12, 0))
        self.status = ctk.CTkLabel(right, text="● Idle", text_color=MUTED, anchor="w", font=("Segoe UI", 12))
        self.status.grid(row=4, column=0, sticky="ew", pady=(10, 0))

    def _field(self, parent, label, var, placeholder, r, c):
        box = ctk.CTkFrame(parent, fg_color="transparent")
        box.grid(row=r, column=c, sticky="ew", padx=14, pady=(12 if r == 0 else 4, 12 if r == 1 else 4))
        ctk.CTkLabel(box, text=label.upper(), font=("Segoe UI", 10, "bold"), text_color=MUTED).pack(anchor="w")
        ctk.CTkEntry(box, textvariable=var, placeholder_text=placeholder, height=36, fg_color=FIELD,
                     border_width=0, corner_radius=8).pack(fill="x", pady=(4, 0))

    # ---- game list
    def _load_games(self):
        cached = load_json(CACHE_FILE, [])
        if cached:
            self.games = cached
            self._render_list()

        def work():
            try:
                games = fetch_games()
                save_json(CACHE_FILE, games)
                self.events.put(("games", games))
            except Exception:
                self.events.put(("games_failed", ""))

        threading.Thread(target=work, daemon=True).start()

    def _render_list(self):
        for b in self.row_buttons:
            b.destroy()
        self.row_buttons = []
        q = self.search.get().strip().lower()
        if q:
            matches = [g for g in self.games if q in g["name"].lower()]
        else:
            by_name = {g["name"].lower(): g for g in self.games}
            matches = [by_name[n.lower()] for n in PINNED if n.lower() in by_name]
            matches += [g for g in self.games if g not in matches]
        total = len(matches)
        for g in matches[:60]:
            sel = self.selected and self.selected["id"] == g["id"]
            b = ctk.CTkButton(self.list, text=g["name"], anchor="w", height=36, corner_radius=8,
                              fg_color=ACCENT if sel else "transparent",
                              hover_color=ACCENT_H if sel else CARD, text_color=TEXT,
                              font=("Segoe UI", 12), command=lambda g=g: self._select(g))
            b.pack(fill="x", padx=4, pady=1)
            self.row_buttons.append(b)
        if self.games:
            self.list_note.configure(text=f"{len(self.games):,} games · showing {min(total, 60)}"
                                          + (" (type to narrow)" if total > 60 else ""))

    def _select(self, game):
        self.selected = game
        self._render_list()
        self._refresh_preview()
        if self.running:
            self._start()  # live-switch game

    # ---- preview
    def _name(self):
        if self.custom_id.get().strip():
            return self.selected["name"] if self.selected else "Custom app"
        return self.selected["name"] if self.selected else "Select a game"

    def _refresh_preview(self):
        name = self._name()
        self.p_name.configure(text=name)
        self.avatar.configure(text=(name[:1].upper() if self.selected or self.custom_id.get() else "?"))
        self.p_details.configure(text=self.details.get())
        self.p_state.configure(text=self.state_text.get())
        self._tick(reschedule=False)

    def _offset(self):
        try:
            return max(0, int(float(self.minutes.get() or 0))) * 60
        except ValueError:
            return 0

    def _tick(self, reschedule=True):
        if self.running and self.start_ts:
            s = int(time.time() - self.start_ts)
            h, m, sec = s // 3600, (s % 3600) // 60, s % 60
            self.p_time.configure(text=f"{h:02d}:{m:02d}:{sec:02d} elapsed" if h else f"{m:02d}:{sec:02d} elapsed")
        else:
            self.p_time.configure(text="")
        if reschedule:
            self.after(1000, self._tick)

    # ---- actions
    def _toggle(self):
        if self.running:
            self.worker.send("stop")
            self._set_status("Stopping…", MUTED)
        else:
            self._start()

    def _start(self):
        cid = self.custom_id.get().strip() or (self.selected or {}).get("id")
        if not cid:
            self._set_status("Pick a game first.", RED)
            return
        if not self.running or not self.start_ts:
            self.start_ts = time.time() - self._offset()
        self._set_status("Connecting…", MUTED)
        self.worker.send("start", client_id=str(cid), details=self.details.get().strip(),
                         state=self.state_text.get().strip(), start=int(self.start_ts))
        self._save()

    def _set_status(self, text, color):
        self.status.configure(text=f"● {text}", text_color=color)

    def _poll(self):
        try:
            while True:
                kind, data = self.events.get_nowait()
                if kind == "games":
                    self.games = data
                    self._render_list()
                elif kind == "games_failed" and not self.games:
                    self.list_note.configure(text="Couldn't load the game list (check your connection).")
                elif kind == "started":
                    self.running = True
                    self.btn.configure(text="Stop status", fg_color=RED, hover_color=RED_H)
                    self._set_status(f"Live as “{self._name()}”", GREEN)
                elif kind == "stopped":
                    self.running, self.start_ts = False, None
                    self.btn.configure(text="Start status", fg_color=GREEN, hover_color=GREEN_H)
                    self._set_status("Idle", MUTED)
                    self._tick(reschedule=False)
                elif kind == "error":
                    self.running, self.start_ts = False, None
                    self.btn.configure(text="Start status", fg_color=GREEN, hover_color=GREEN_H)
                    self._set_status(data, RED)
                    self._tick(reschedule=False)
        except queue.Empty:
            pass
        self.after(100, self._poll)

    # ---- persistence
    def _save(self):
        save_json(CONFIG_FILE, {"game": self.selected, "details": self.details.get(),
                                "state": self.state_text.get(), "minutes": self.minutes.get(),
                                "custom_id": self.custom_id.get()})

    def _restore(self):
        cfg = load_json(CONFIG_FILE, {})
        self.selected = cfg.get("game")
        self.details.set(cfg.get("details", ""))
        self.state_text.set(cfg.get("state", ""))
        self.minutes.set(cfg.get("minutes", "0"))
        self.custom_id.set(cfg.get("custom_id", ""))
        self._render_list()
        self._refresh_preview()

    def _close(self):
        self._save()
        self.worker.send("quit")
        self.after(200, self.destroy)


if __name__ == "__main__":
    App().mainloop()
