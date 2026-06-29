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

---

## 1. TrueNAS Linux VM
1. In TrueNAS, create a VM: ~2 vCPU, 2 GB RAM, ~20 GB disk. Install a minimal
   headless Debian/Ubuntu Server.
2. Install Docker + the compose plugin in the VM.
3. Put the game installs on a TrueNAS dataset and the shared data on another
   (e.g. `/mnt/lan/games` and `/mnt/lan/data` with `Profiles/ Demos/ Stats/`).
   Mount both into the VM.

## 2. Deploy the stack
```
cd lan-games/server
cp .env.example .env        # then edit GAMES_DIR, DATA_DIR, ZTNET_* values
docker compose up -d
```
- `ut99` and `mumble` use host networking so they're reachable on the ZeroTier
  interface. Finish the TODOs in `ut99/Dockerfile` first (469e launch command).
- Create the Mumble channels per `mumble/CHANNELS.md`.

## 3. Self-hosted ZeroTier controller (ZTNET) -- no device cap
The `ztnet*` services run your own controller, so there is **no 10-device free
limit** -- all 17 AIOs + the server + any guest can join for free.
1. Open `http://<VM-IP>:3000`, create the admin account, set `NEXTAUTH_URL` in
   `.env` to that same URL.
2. Create a network. Note its **Network ID**. Set an auto-assign IP range.
3. Verify against https://github.com/sinamics/ztnet for current image tags/steps.
   (Lighter alternative if preferred: ztncui, https://github.com/key-networks/ztncui-containerized)

## 4. Join the machines (and the clone-identity gotcha)
On each machine install the ZeroTier client and join the Network ID
(`zerotier-cli join <id>` or the tray app), then **authorize** it in ZTNET.

**Imaging caveat:** ZeroTier creates a unique node identity on first run. If you
install + join on the golden master and then clone, every clone shares one
identity and they collide. Pick one:
- **Reset on each clone:** ship ZeroTier installed but *not joined* in the image;
  on each clone, stop the service, delete `identity.public` + `identity.secret`
  from `C:\ProgramData\ZeroTier\One\`, start it, then join. Each regenerates a
  fresh identity.
- **Or** install/join ZeroTier as a post-clone step per machine.

The server VM also joins the network; give it a stable ZeroTier IP -- that's the
address the launcher probes (after the local-IP candidate).

## 5. SMB share for Profiles / Demos
Share the `Profiles/` and `Demos/` folders from the TrueNAS dataset using
TrueNAS's native SMB (no container needed). Point each launcher's
`profiles_dir` / `demos_dir` at the local synced copy (see Syncthing) -- the
launcher never blocks on the network.

## 6. Syncthing
Run Syncthing on the TrueNAS (canonical) and on each AIO. Share `Profiles/`,
`Demos/`, and `Stats/` so each machine's local copy mirrors the server. When an
off-grid box rejoins the network/ZeroTier, Syncthing reconciles automatically.
Per-match stats are timestamped files, so they merge without conflicts.

## 7. Schedule the trash purge
Daily job that runs `purge_trash.py` against the Demos folder:
- Linux VM: a cron entry, e.g. `0 4 * * * python3 /path/server/purge_trash.py /mnt/lan/data/Demos`
- Off-grid Windows: `start-offgrid.ps1` runs it on launch; or a Scheduled Task.

## 8. Off-grid events
Run `windows-offgrid/start-offgrid.ps1` on a spare AIO. No ZeroTier -- clients
connect to that machine's static IP over the switch. Sync catches up later.

---

## Open TODOs (verify before first real event)
- 469e Linux + Windows dedicated-server launch commands.
- Mumble image tag; enable Ice for the bridge.
- ZTNET image tags vs upstream.
- The team-reporting mutator + the bridge itself (next build task).
- 469e stats logging config + which stats display tool.
