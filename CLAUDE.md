# CLAUDE.md — context for Claude Code

## What this is
Tooling for a portable, ~quarterly LAN party on 17 identical Windows 11 Pro AIOs,
playing UT99 (OldUnreal 469e) and AoE2: The Conquerors. The host controls
everything; family/friends show up and play. New faces every event.

## Components
- `launcher/launcher.py` — self-contained Windows player switcher (Python + Tkinter,
  shipped as one PyInstaller .exe; nothing to install on the AIOs). Picks a player,
  PIN-gates, swaps their UT config into place, launches a game, saves config back on
  logout. Also a shared demo library.
- `server/` (to build) — UT99 dedicated server + Mumble voice server + a Python
  "bridge" that reads live UT team state and moves players between Mumble channels.

## Key decisions / conventions
- Deployable bundle lives at `C:\LANgames\` (games + Launcher.exe + Profiles + Demos).
  This repo is code only; never commit games, VM images, profiles, demos, binaries.
- Paths come from `config.json` next to the exe (created from defaults on first run).
  Never hardcode machine paths in code.
- Per-player UT data = the whole `User.ini` (keybinds, name, model, sensitivity),
  swapped as a file. The only INI edit is `[DefaultPlayer] Name=` for new players.
  AoE2 needs nothing per-player (names typed in-game; hotkeys are defaults).
- Profiles: `Profiles\<name>\User.ini` + `profile.json` ({pin: mmdd, screen_name}).
  PINs are non-secure (birthday mmdd) — just to prevent accidental overwrites.
- Demos: `Demos\Tutorials\`, `Demos\Shared\<name>\`, `Demos\.trash\<name>\`. Public
  read; owner-only upload/delete; delete is soft (90-day trash). Purge will run on the
  always-on server; the launcher purges opportunistically for now.
- Server stack runs as a Linux VM at home (TrueNAS) or natively on a Windows AIO
  off-grid; same config either way, only binaries differ. Machines reach it via a
  ZeroTier overlay (chosen because it carries LAN broadcast, so UT/AoE2 discovery work
  remotely). Off-grid uses a plain switch + static IPs; the launcher probes a candidate
  list (local IP, then ZeroTier address) and uses whichever answers.
- Profiles/demos sync between server homes via Syncthing; TrueNAS is canonical.

## Code style
- Single-file launcher for now; keep it readable for a non-developer owner.
- Wrap file ops in try/except and surface errors via messagebox; never crash.
- Prefer whole-file copies over parsing where possible.

## Testing
- The GUI needs tkinter; file logic can be tested headless by stubbing tkinter in
  sys.modules and calling the module-level helpers (create_profile, upload_demo,
  soft_delete, restore_demo, purge_old_trash, download_demo, ...).

## Roadmap
1. Server sync: point demos_dir/profiles at the server share; wire Syncthing.
2. UT server-side mutator (UnrealScript, TcpLink) -> bridge -> Mumble channel moves.
3. Mumble launch from the launcher, tied to the logged-in identity.
