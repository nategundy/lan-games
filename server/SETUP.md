# Server setup runbook

The server runs in two places that stay equivalent by syncing data, not by
moving a machine:

- **Home TrueNAS (primary):** a Linux VM running this stack, always on, reachable
  anywhere over your self-hosted ZeroTier network.
- **Off-grid (alternate):** the same game + voice servers running natively on a
  spare Windows AIO, on a plain switch with no internet. See
  `windows-offgrid/start-offgrid.ps1`.

Profiles, Demos, and Stats are the shared data. TrueNAS is the canonical copy;
Syncthing reconciles the off-grid box when it's back online.

> **UT99 caveat:** the `ut99` service is a *candidate engine*, not a copy of your
> tuned server. Your config/mutators/maps/mapvote are the source of truth and
> must be validated against it first — see `ut99/MIGRATION.md` before relying on it.

---

## 1. TrueNAS Linux VM
1. In TrueNAS, create a VM: ~2 vCPU, 2 GB RAM, ~20 GB disk. Install a minimal
   headless Debian/Ubuntu Server.
2. Install Docker + the compose plugin in the VM.
3. Put game installs on a TrueNAS dataset and shared data on another
   (e.g. `/mnt/lan/games` and `/mnt/lan/data` with `Profiles/ Demos/ Stats/`).
   Mount both into the VM.

## 2. Deploy the stack
```
cd lan-games/server
cp .env.example .env        # edit GAMES_DIR, DATA_DIR, UT_*, ZTNET_* values
docker compose up -d
```
Real images are now referenced (no build needed for a first bring-up):
- **UT99:** `lacledeslan/gamesvr-ut99` (469e engine). Set your launch command
  (map / gametype / your mapvote) and mount your content — but VALIDATE against
  your real server per `ut99/MIGRATION.md` before trusting it. The from-scratch
  `ut99/Dockerfile` is the alternative if you'd rather containerize your own.
- **Mumble:** `mumblevoip/mumble-server` (official).
- **ZTNET:** controller stack; verify tags vs upstream.

## 3. Mumble channels + Ice (the bridge hook)
- Create the channels per `mumble/CHANNELS.md` (Lobby + Red/Blue/Green/Gold).
- Ice is enabled in `mumble/mumble-server.ini` on `127.0.0.1:6502`. Set a real
  `icesecretwrite` value there and give the **same secret to the bridge** — that's
  how the bridge is allowed to move users between channels.

## 4. Self-hosted ZeroTier controller (ZTNET) -- no device cap
No 10-device free limit — all 17 AIOs + the server + guests join for free.
1. Open `http://<VM-IP>:3000`, create the admin account, set `NEXTAUTH_URL`.
2. Create a network. Note its **Network ID**. Set an auto-assign IP range.
3. Verify image tags/steps vs https://github.com/sinamics/ztnet
   (lighter alternative: ztncui, github.com/key-networks/ztncui-containerized).

## 5. Join the machines (and the clone-identity gotcha)
Install the ZeroTier client on each, join the Network ID, then **authorize** it
in ZTNET. ZeroTier creates a unique identity on first run, so if you install +
join on the golden master and clone, every clone collides on one identity. Fix:
ship it installed but NOT joined, and on each clone delete `identity.public` +
`identity.secret` from `C:\ProgramData\ZeroTier\One\`, then start + join. Give the
server VM a stable ZeroTier IP — that's the address the launcher probes.

## 6. SMB share for Profiles / Demos
Share `Profiles/` and `Demos/` from the TrueNAS dataset via native SMB. Point each
launcher's `profiles_dir` / `demos_dir` at the local synced copy (Syncthing) so
the launcher never blocks on the network.

## 7. Syncthing
Run Syncthing on the TrueNAS (canonical) and each AIO; share `Profiles/`,
`Demos/`, `Stats/`. Off-grid boxes reconcile when they rejoin. Per-match stat
files are timestamped, so they merge without conflicts.

## 8. Schedule the trash purge
- Linux VM cron: `0 4 * * * python3 /path/server/purge_trash.py /mnt/lan/data/Demos`
- Off-grid Windows: `start-offgrid.ps1` runs it on launch, or a Scheduled Task.

## 9. Off-grid events
Run `windows-offgrid/start-offgrid.ps1` on a spare AIO. No ZeroTier — clients
connect to its static IP over the switch. Sync catches up later.

---

## Resolved vs open
Resolved: UT99 469e engine image + launch command; Mumble official image + Ice
setup; ZTNET stack.

Still open (verify before the first real event):
- **Validate the UT99 container against your real tuned server** (`MIGRATION.md`).
- Your mapvote package name + custom map list + the Ice secret value.
- Mumble image tag pin + confirm the custom-config-file env var name.
- ZTNET image tags vs upstream.
- The team-reporting mutator + the bridge itself (next build task).
- 469e stats-logging config + which stats display tool.
