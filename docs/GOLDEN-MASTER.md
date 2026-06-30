# Golden Master build checklist

Build and validate ONE AIO until it's flawless, then clone it to all 17.
Work top to bottom. Anything marked **report back** is feedback worth bringing
to the next planning session.

---

## Phase 0 — gather before you sit down
- [ ] `OldUnreal-UTPatch469e-Windows-x86.zip` (101 MB) downloaded
      (optionally verify with `Get-FileHash <file> -Algorithm SHA256`)
- [ ] `Launcher.exe` built from the repo (or `launcher.py` + Python on the machine)
- [ ] Mumble client installer
- [ ] ZeroTier client installer
- [ ] Decide the bundle path: `C:\LANgames` (NOT under Program Files)

## Phase 1 — patch UT99 to 469e
- [ ] Copy the whole UT folder to `UT99-backup` (your undo button)
- [ ] Extract the 469e zip's contents OVER the working UT folder; overwrite when asked
- [ ] Confirm your maps / mutators / mapvote and any edited .ini are still present;
      reapply from backup anything the patch overwrote
- [ ] Launch UT; set renderer to **Direct3D 11** (or Vulkan)
- [ ] Confirm it launches the way you expect, resolution/look correct **(report back if a CD prompt or oddity appears)**
- [ ] Confirm mapvote + custom maps work

## Phase 2 — settle DxWnd (kills the machine-to-machine drift)
- [ ] Make sure DxWnd is **not** hooking `UnrealTournament.exe` (469e handles UT)
- [ ] Test AoE2 Conquerors on Win11 **without** DxWnd
- [ ] If AoE2 is clean -> remove DxWnd. If it has display issues -> keep a DxWnd
      profile for AoE2 ONLY **(report back which)**

## Phase 3 — bundle + launcher
- [ ] Lay out `C:\LANgames\` with `UT99\`, `AoE2\`, `Launcher.exe`
- [ ] Copy `config.example.json` -> `config.json` next to the exe; edit all paths
      to the real `C:\LANgames` locations
- [ ] Confirm `ut_demos_dir` points where UT actually writes `.dem` files

## Phase 4 — the DefaultUser.ini template (the launcher's missing piece)
- [ ] In UT, set your improved keybinds the way a new player should start
- [ ] Reserve the mouse thumb button (Mouse4) for PTT — leave it UNBOUND in UT
- [ ] Set a sensible default player setup
- [ ] Copy that `UT99\System\User.ini` to `C:\LANgames\Templates\DefaultUser.ini`
- [ ] **Report back:** confirm mouse sensitivity lives in `User.ini` (so the
      whole-file swap captures it) and not in `UnrealTournament.ini`

## Phase 5 — voice client
- [ ] Install the Mumble client
- [ ] Set its global Push-to-Talk shortcut = Mouse4 (works in both games)
      (server-side voice comes later; just confirm the client + PTT key here)

## Phase 6 — dry run (this validates the whole launcher)
- [ ] Launch `Launcher.exe`; create a **New player** -> confirm they inherit your
      DefaultUser.ini keybinds
- [ ] Log in, launch UT, rebind a key mid-game, exit, **Log out** -> confirm the
      change saved back to the profile
- [ ] Log in again as that player -> confirm the rebind persisted
- [ ] Launch AoE2 from the launcher -> confirm it runs; type a name in-game
- [ ] Demos: record a short UT demo, Upload it, confirm it lists; Delete it
      (goes to trash), then Restore it

## Phase 7 — network prep (rides along in the image)
- [ ] Install the ZeroTier client but DO NOT join on the master
      (avoids the clone-identity collision — see `server/SETUP.md`)

## Phase 8 — image and clone
- [ ] With the master flawless, capture the disk image
- [ ] Clone to the other 16
- [ ] On EACH clone: reset the ZeroTier identity (delete `identity.public` +
      `identity.secret` from `C:\ProgramData\ZeroTier\One\`), start it, join the
      network, authorize in ZTNET
- [ ] Set static IPs for off-grid LAN play (or rely on the network)

---

## Report back after the run
- Anything surprising about the 469e patch (mods needing reapply, renderer, launch)
- Where mouse sensitivity actually lives, and whether the User.ini swap caught it
- The AoE2 DxWnd outcome (kept for AoE2, or dropped entirely)
- Whether `player.nfx` / in-game names behaved as expected
