# lan-games

Portable LAN-party toolkit for a 17-machine setup running Unreal Tournament '99
(GOTY, OldUnreal 469e) and Age of Empires II: The Conquerors.

## Components
- **Launcher** — a self-contained Windows player switcher: pick your name, enter a
  PIN, your UT settings load, launch a game. Includes a shared demo library
  (tutorials, per-player demos, upload/download, 90-day trash).
- **Server** *(planned)* — UT99 dedicated server + Mumble voice + a team-following
  bridge. Runs as a Linux VM (home/TrueNAS) or natively on Windows (off-grid).
- Machines find the server over a ZeroTier overlay, or a plain LAN switch off-grid.

## This repo is code only
The games, VM images, player profiles, demo files, and large binaries are **not**
in here (see `.gitignore`). The deployable bundle lives at `C:\LANgames\` on each
machine; this repo is the *source you build that bundle from*.

## Layout
```
lan-games/
  launcher/
    launcher.py          player switcher + demo library (Python/Tkinter)
    config.example.json  copy to config.json and edit paths per machine
  server/                (planned) bridge, Mumble + UT server config, setup scripts
  templates/             your DefaultUser.ini (good keybinds) for new players
  README.md
  CLAUDE.md              context + conventions for Claude Code
  .gitignore
```

## Quick start
1. `copy launcher\config.example.json launcher\config.json` and edit the paths.
2. Run it: `python launcher/launcher.py`
3. Build the standalone exe:
   ```
   pip install pyinstaller
   pyinstaller --onefile --noconsole --name Launcher launcher/launcher.py
   ```
   Drop `Launcher.exe` in `C:\LANgames\` with a desktop shortcut.

## Status
- [x] Launcher core: login, PIN, profile swap, save-back, game launch
- [x] Demo library: tutorials + per-player, upload/download, soft-delete trash
- [ ] Server sync (profiles/demos live on the server and follow players)
- [ ] Voice (Mumble) + team-following bridge
