"""
LAN Party Launcher (v1)
=======================

A self-contained player switcher + demo library for a portable UT99 + AoE2 LAN.

Screens:
  - Login: tile per saved player + "New player"; PIN (mmdd) gate.
  - Game choice: launch UT or AoE2, or open Demos, or log out (saves settings).
  - Demos: one dropdown picks what to view - "Tutorials" on top, then each
    player, then "My trash". Download any demo; on your own list you can also
    upload and delete; delete is a soft-delete to trash, restorable for 90 days.

On login a player's UT User.ini is copied into place; on log out it's copied
back, so mid-session rebinds follow them next time.

NOT here yet:
  - Server auto-probe + sync (right now profiles/demos live under local paths
    from config.json; the server share + Syncthing get layered on next).
  - The 90-day trash purge will run on the always-on server; for now the
    launcher also purges opportunistically when the demos screen opens.
  - Voice (Mumble) launch + the team-following bridge.

Edit paths in config.json (created next to this program on first run).

Build to a single .exe:
  pip install pyinstaller
  pyinstaller --onefile --noconsole --name Launcher launcher.py
The resulting Launcher.exe goes in C:\\LANgames\\ with a desktop shortcut.
"""

import os
import sys
import json
import time
import shutil
import subprocess
import tkinter as tk
from tkinter import messagebox, filedialog


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

def app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


CONFIG_PATH = os.path.join(app_dir(), "config.json")

DEFAULT_CONFIG = {
    "lan_root": r"C:\LANgames",
    "profiles_dir": r"C:\LANgames\Profiles",
    "default_template": r"C:\LANgames\Templates\DefaultUser.ini",
    "ut_exe": r"C:\LANgames\UT99\System\UnrealTournament.exe",
    "ut_userini": r"C:\LANgames\UT99\System\User.ini",
    "ut_demos_dir": r"C:\LANgames\UT99\System",
    "aoe2_exe": r"C:\LANgames\AoE2\age2_x1.exe",
    "demos_dir": r"C:\LANgames\Demos",
    "fullscreen": False,
}

TRASH_DAYS = 90


def load_config():
    if not os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump(DEFAULT_CONFIG, f, indent=2)
        except OSError:
            pass
        return dict(DEFAULT_CONFIG)
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, ValueError):
        return dict(DEFAULT_CONFIG)
    merged = dict(DEFAULT_CONFIG)
    merged.update(cfg)
    return merged


# ---------------------------------------------------------------------------
# Profile storage
#   Profiles\<name>\User.ini       <- the swapped UT config
#   Profiles\<name>\profile.json   <- {"pin": "0105", "screen_name": "Reaper99"}
# ---------------------------------------------------------------------------

def profiles_dir(cfg):
    d = cfg["profiles_dir"]
    os.makedirs(d, exist_ok=True)
    return d


def list_profiles(cfg):
    d = profiles_dir(cfg)
    names = []
    for entry in os.listdir(d):
        if os.path.isfile(os.path.join(d, entry, "profile.json")):
            names.append(entry)
    names.sort(key=str.lower)
    return names


def profile_paths(cfg, name):
    base = os.path.join(profiles_dir(cfg), name)
    return base, os.path.join(base, "User.ini"), os.path.join(base, "profile.json")


def read_profile_meta(cfg, name):
    _, _, meta_path = profile_paths(cfg, name)
    try:
        with open(meta_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"pin": "", "screen_name": name}


def set_ini_player_name(ini_path, screen_name):
    """Set Name= under [DefaultPlayer] in a UT User.ini (line-based)."""
    try:
        with open(ini_path, "r", encoding="latin-1") as f:
            lines = f.read().split("\n")
    except OSError:
        return

    out, in_default, name_set, found_default = [], False, False, False
    for line in lines:
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            if in_default and not name_set:
                out.append("Name=" + screen_name)
                name_set = True
            in_default = (s.lower() == "[defaultplayer]")
            found_default = found_default or in_default
            out.append(line)
            continue
        if in_default and s.lower().startswith("name="):
            out.append("Name=" + screen_name)
            name_set = True
            continue
        out.append(line)

    if in_default and not name_set:
        out.append("Name=" + screen_name)
    if not found_default:
        out.append("[DefaultPlayer]")
        out.append("Name=" + screen_name)

    try:
        with open(ini_path, "w", encoding="latin-1") as f:
            f.write("\n".join(out))
    except OSError:
        pass


def create_profile(cfg, name, screen_name, pin):
    base, user_ini, meta_path = profile_paths(cfg, name)
    os.makedirs(base, exist_ok=True)
    template = cfg["default_template"]
    if os.path.exists(template):
        shutil.copy(template, user_ini)
        set_ini_player_name(user_ini, screen_name)
    else:
        with open(user_ini, "w", encoding="latin-1") as f:
            f.write("[DefaultPlayer]\nName=" + screen_name + "\n")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump({"pin": pin, "screen_name": screen_name}, f, indent=2)


def load_player_into_game(cfg, name):
    _, user_ini, _ = profile_paths(cfg, name)
    if not os.path.exists(user_ini):
        return False
    try:
        os.makedirs(os.path.dirname(cfg["ut_userini"]), exist_ok=True)
        shutil.copy(user_ini, cfg["ut_userini"])
        return True
    except OSError:
        return False


def save_player_from_game(cfg, name):
    _, user_ini, _ = profile_paths(cfg, name)
    if not os.path.exists(cfg["ut_userini"]):
        return
    try:
        shutil.copy(cfg["ut_userini"], user_ini)
    except OSError:
        pass


def launch_game(exe_path):
    if not os.path.exists(exe_path):
        messagebox.showerror("Not found", "Could not find:\n" + exe_path +
                             "\n\nFix the path in config.json.")
        return
    try:
        subprocess.Popen([exe_path], cwd=os.path.dirname(exe_path))
    except OSError as e:
        messagebox.showerror("Launch failed", str(e))


# ---------------------------------------------------------------------------
# Demo library
#   Demos\Tutorials\*.dem
#   Demos\Shared\<name>\*.dem
#   Demos\.trash\<name>\*.dem (+ a <file>.json sidecar with the delete time)
# ---------------------------------------------------------------------------

def demos_root(cfg):
    d = cfg["demos_dir"]
    os.makedirs(d, exist_ok=True)
    return d


def tutorials_dir(cfg):
    d = os.path.join(demos_root(cfg), "Tutorials")
    os.makedirs(d, exist_ok=True)
    return d


def shared_dir(cfg, name):
    d = os.path.join(demos_root(cfg), "Shared", name)
    os.makedirs(d, exist_ok=True)
    return d


def trash_dir(cfg, name):
    d = os.path.join(demos_root(cfg), ".trash", name)
    os.makedirs(d, exist_ok=True)
    return d


def _dems(folder):
    try:
        return sorted([f for f in os.listdir(folder) if f.lower().endswith(".dem")],
                      key=str.lower)
    except OSError:
        return []


def list_tutorials(cfg):
    return _dems(tutorials_dir(cfg))


def list_shared(cfg, name):
    return _dems(shared_dir(cfg, name))


def list_trash(cfg, name):
    return _dems(trash_dir(cfg, name))


def upload_demo(cfg, name, local_path):
    shutil.copy(local_path, os.path.join(shared_dir(cfg, name), os.path.basename(local_path)))


def download_demo(cfg, src_path):
    os.makedirs(cfg["ut_demos_dir"], exist_ok=True)
    shutil.copy(src_path, os.path.join(cfg["ut_demos_dir"], os.path.basename(src_path)))


def soft_delete(cfg, name, filename):
    src = os.path.join(shared_dir(cfg, name), filename)
    dst = os.path.join(trash_dir(cfg, name), filename)
    shutil.move(src, dst)
    with open(dst + ".json", "w", encoding="utf-8") as f:
        json.dump({"deleted": time.time()}, f)


def restore_demo(cfg, name, filename):
    src = os.path.join(trash_dir(cfg, name), filename)
    shutil.move(src, os.path.join(shared_dir(cfg, name), filename))
    meta = src + ".json"
    if os.path.exists(meta):
        try:
            os.remove(meta)
        except OSError:
            pass


def purge_old_trash(cfg):
    """Opportunistic cleanup; the always-on server will own this later."""
    root = os.path.join(demos_root(cfg), ".trash")
    if not os.path.isdir(root):
        return
    cutoff = time.time() - TRASH_DAYS * 86400
    for user in os.listdir(root):
        udir = os.path.join(root, user)
        if not os.path.isdir(udir):
            continue
        for f in os.listdir(udir):
            if not f.lower().endswith(".dem"):
                continue
            meta = os.path.join(udir, f + ".json")
            deleted = 0
            try:
                with open(meta, "r", encoding="utf-8") as mf:
                    deleted = json.load(mf).get("deleted", 0)
            except (OSError, ValueError):
                deleted = 0
            if deleted and deleted < cutoff:
                for p in (os.path.join(udir, f), meta):
                    try:
                        os.remove(p)
                    except OSError:
                        pass


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------

PAD = 12
BG = "#1e1e1e"


def center_over_parent(win, parent):
    win.update_idletasks()
    w, h = win.winfo_reqwidth(), win.winfo_reqheight()
    px, py = parent.winfo_rootx(), parent.winfo_rooty()
    pw, ph = parent.winfo_width(), parent.winfo_height()
    x = px + max(0, (pw - w) // 2)
    y = py + max(0, (ph - h) // 2)
    win.geometry("+%d+%d" % (x, y))


class PinDialog(tk.Toplevel):
    def __init__(self, parent, title, prompt):
        super().__init__(parent)
        self.withdraw()
        self.result = None
        self.title(title)
        self.resizable(False, False)
        self.transient(parent)

        tk.Label(self, text=prompt, font=("Segoe UI", 11)).pack(padx=24, pady=(20, 8))
        self.var = tk.StringVar()
        entry = tk.Entry(self, textvariable=self.var, show="*", justify="center",
                         font=("Segoe UI", 18), width=8)
        entry.pack(padx=24, pady=4)
        entry.bind("<Return>", lambda e: self._ok())
        entry.bind("<Escape>", lambda e: self._cancel())

        row = tk.Frame(self)
        row.pack(pady=(8, 18))
        tk.Button(row, text="OK", width=10, command=self._ok).pack(side="left", padx=6)
        tk.Button(row, text="Cancel", width=10, command=self._cancel).pack(side="left", padx=6)

        center_over_parent(self, parent)
        self.deiconify()
        entry.focus_set()
        self.grab_set()
        self.wait_window(self)

    def _ok(self):
        self.result = self.var.get().strip()
        self.destroy()

    def _cancel(self):
        self.result = None
        self.destroy()


class NewPlayerDialog(tk.Toplevel):
    def __init__(self, parent, existing_names):
        super().__init__(parent)
        self.withdraw()
        self.result = None
        self.existing = {n.lower() for n in existing_names}
        self.title("New player")
        self.resizable(False, False)
        self.transient(parent)

        form = tk.Frame(self)
        form.pack(padx=24, pady=20)

        self.name = tk.StringVar()
        self.screen = tk.StringVar()
        self.pin = tk.StringVar()
        rows = [
            ("Your name (e.g. Mike T)", self.name, False),
            ("In-game name (e.g. Reaper99)", self.screen, False),
            ("PIN - your birthday mmdd", self.pin, True),
        ]
        for i, (label, var, mask) in enumerate(rows):
            tk.Label(form, text=label, font=("Segoe UI", 10)).grid(row=i, column=0,
                                                                   sticky="w", pady=4)
            tk.Entry(form, textvariable=var, width=24,
                     show="*" if mask else "").grid(row=i, column=1, padx=(10, 0), pady=4)

        row = tk.Frame(self)
        row.pack(pady=(0, 18))
        tk.Button(row, text="Create", width=10, command=self._ok).pack(side="left", padx=6)
        tk.Button(row, text="Cancel", width=10, command=self.destroy).pack(side="left", padx=6)

        center_over_parent(self, parent)
        self.deiconify()
        self.grab_set()
        self.wait_window(self)

    def _ok(self):
        name = self.name.get().strip()
        screen = self.screen.get().strip() or name
        pin = self.pin.get().strip()
        if not name:
            messagebox.showwarning("Hold on", "Please enter your name.", parent=self)
            return
        if name.lower() in self.existing:
            messagebox.showwarning("Hold on", "That name already has a profile.", parent=self)
            return
        if not (pin.isdigit() and len(pin) == 4):
            messagebox.showwarning("Hold on", "PIN must be 4 digits (mmdd).", parent=self)
            return
        self.result = (name, screen, pin)
        self.destroy()


class LauncherApp(tk.Tk):
    def __init__(self, cfg):
        super().__init__()
        self.cfg = cfg
        self.current_player = None
        self.current_screen = None
        self.title("LAN Party")
        self.geometry("760x600")
        self.configure(bg=BG)
        if cfg.get("fullscreen"):
            self.attributes("-fullscreen", True)
        self.bind("<Escape>", lambda e: self.attributes("-fullscreen", False))
        self.container = tk.Frame(self, bg=BG)
        self.container.pack(fill="both", expand=True)
        self.show_login()

    def _clear(self):
        for w in self.container.winfo_children():
            w.destroy()

    # --- login ------------------------------------------------------------
    def show_login(self):
        self.current_player = None
        self.current_screen = None
        self._clear()
        tk.Label(self.container, text="Who's playing?", font=("Segoe UI", 22),
                 bg=BG, fg="white").pack(pady=(28, 4))
        tk.Label(self.container, text="Tap your name, then enter your PIN",
                 font=("Segoe UI", 11), bg=BG, fg="#aaaaaa").pack(pady=(0, 20))

        grid = tk.Frame(self.container, bg=BG)
        grid.pack()
        names = list_profiles(self.cfg)
        cols = 3
        for i, name in enumerate(names):
            tk.Button(grid, text=name, width=18, height=2, font=("Segoe UI", 12),
                      command=lambda n=name: self.on_pick(n)).grid(
                          row=i // cols, column=i % cols, padx=PAD, pady=PAD)
        idx = len(names)
        tk.Button(grid, text="+ New player", width=18, height=2, font=("Segoe UI", 12),
                  command=self.on_new_player).grid(row=idx // cols, column=idx % cols,
                                                   padx=PAD, pady=PAD)

    def on_pick(self, name):
        meta = read_profile_meta(self.cfg, name)
        dlg = PinDialog(self, "PIN", name + " - enter your PIN")
        if dlg.result is None:
            return
        if dlg.result != meta.get("pin", ""):
            messagebox.showwarning("Nope", "That PIN doesn't match.")
            return
        if not load_player_into_game(self.cfg, name):
            messagebox.showwarning("Heads up",
                                   "Logged in, but couldn't copy User.ini into UT.\n"
                                   "Check the paths in config.json.")
        self.current_player = name
        self.current_screen = meta.get("screen_name", name)
        self.show_game_choice()

    def on_new_player(self):
        dlg = NewPlayerDialog(self, list_profiles(self.cfg))
        if dlg.result is None:
            return
        name, screen, pin = dlg.result
        create_profile(self.cfg, name, screen, pin)
        load_player_into_game(self.cfg, name)
        self.current_player = name
        self.current_screen = screen
        self.show_game_choice()

    # --- game choice ------------------------------------------------------
    def show_game_choice(self):
        self._clear()
        tk.Label(self.container, text="Welcome, " + self.current_player,
                 font=("Segoe UI", 20), bg=BG, fg="white").pack(pady=(36, 2))
        tk.Label(self.container, text="Playing as " + (self.current_screen or ""),
                 font=("Segoe UI", 11), bg=BG, fg="#aaaaaa").pack(pady=(0, 28))

        row = tk.Frame(self.container, bg=BG)
        row.pack()
        tk.Button(row, text="Unreal Tournament", width=22, height=3, font=("Segoe UI", 13),
                  command=lambda: launch_game(self.cfg["ut_exe"])).pack(side="left", padx=PAD)
        tk.Button(row, text="Age of Empires II", width=22, height=3, font=("Segoe UI", 13),
                  command=lambda: launch_game(self.cfg["aoe2_exe"])).pack(side="left", padx=PAD)

        tk.Button(self.container, text="Demos", width=28, height=2, font=("Segoe UI", 11),
                  command=self.show_demos).pack(pady=(28, 0))
        tk.Button(self.container, text="Log out (save my settings)", width=28, height=2,
                  font=("Segoe UI", 11), command=self.on_logout).pack(pady=(10, 0))

    def on_logout(self):
        if self.current_player:
            save_player_from_game(self.cfg, self.current_player)
        self.show_login()

    # --- demos ------------------------------------------------------------
    def show_demos(self):
        self._clear()
        purge_old_trash(self.cfg)

        tk.Label(self.container, text="Demos", font=("Segoe UI", 20),
                 bg=BG, fg="white").pack(pady=(24, 8))

        top = tk.Frame(self.container, bg=BG)
        top.pack(pady=(0, 10))
        tk.Label(top, text="Viewing:", font=("Segoe UI", 11),
                 bg=BG, fg="#aaaaaa").pack(side="left", padx=(0, 8))
        options = ["Tutorials"] + list_profiles(self.cfg) + ["My trash"]
        self.view_var = tk.StringVar(value="Tutorials")
        om = tk.OptionMenu(top, self.view_var, *options,
                           command=lambda _: self._refresh_demos())
        om.config(width=18, font=("Segoe UI", 11))
        om.pack(side="left")

        self.demo_list = tk.Listbox(self.container, width=52, height=12,
                                    font=("Segoe UI", 11))
        self.demo_list.pack(pady=8)

        self.demo_actions = tk.Frame(self.container, bg=BG)
        self.demo_actions.pack(pady=(4, 8))

        tk.Button(self.container, text="Back", width=16,
                  command=self.show_game_choice).pack(pady=(14, 0))

        self._refresh_demos()

    def _demos_view(self):
        v = self.view_var.get()
        me = self.current_player
        if v == "Tutorials":
            return tutorials_dir(self.cfg), list_tutorials(self.cfg), "tutorials"
        if v == "My trash":
            return trash_dir(self.cfg, me), list_trash(self.cfg, me), "trash"
        if v == me:
            return shared_dir(self.cfg, me), list_shared(self.cfg, me), "own"
        return shared_dir(self.cfg, v), list_shared(self.cfg, v), "other"

    def _refresh_demos(self):
        folder, files, kind = self._demos_view()
        self._demo_folder = folder
        self.demo_list.delete(0, tk.END)
        for f in files:
            self.demo_list.insert(tk.END, f)

        for w in self.demo_actions.winfo_children():
            w.destroy()
        if kind == "trash":
            tk.Button(self.demo_actions, text="Restore", width=14,
                      command=self._demo_restore).pack(side="left", padx=6)
        else:
            tk.Button(self.demo_actions, text="Download", width=14,
                      command=self._demo_download).pack(side="left", padx=6)
            if kind == "own":
                tk.Button(self.demo_actions, text="Delete", width=14,
                          command=self._demo_delete).pack(side="left", padx=6)
                tk.Button(self.demo_actions, text="Upload a demo", width=16,
                          command=self._demo_upload).pack(side="left", padx=6)

    def _selected_demo(self):
        sel = self.demo_list.curselection()
        if not sel:
            messagebox.showinfo("Pick one", "Select a demo from the list first.")
            return None
        return self.demo_list.get(sel[0])

    def _demo_download(self):
        f = self._selected_demo()
        if not f:
            return
        try:
            download_demo(self.cfg, os.path.join(self._demo_folder, f))
            messagebox.showinfo("Downloaded", f + " is now in your local demos folder.")
        except OSError as e:
            messagebox.showerror("Download failed", str(e))

    def _demo_delete(self):
        f = self._selected_demo()
        if not f:
            return
        try:
            soft_delete(self.cfg, self.current_player, f)
            self._refresh_demos()
        except OSError as e:
            messagebox.showerror("Delete failed", str(e))

    def _demo_upload(self):
        path = filedialog.askopenfilename(
            title="Pick a demo to share",
            initialdir=self.cfg["ut_demos_dir"],
            filetypes=[("UT demos", "*.dem"), ("All files", "*.*")])
        if not path:
            return
        try:
            upload_demo(self.cfg, self.current_player, path)
            self._refresh_demos()
        except OSError as e:
            messagebox.showerror("Upload failed", str(e))

    def _demo_restore(self):
        f = self._selected_demo()
        if not f:
            return
        try:
            restore_demo(self.cfg, self.current_player, f)
            self._refresh_demos()
        except OSError as e:
            messagebox.showerror("Restore failed", str(e))


def main():
    cfg = load_config()
    app = LauncherApp(cfg)
    app.mainloop()


if __name__ == "__main__":
    main()
