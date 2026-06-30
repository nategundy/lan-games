# UT99 dedicated server

The compose file's `ut99` service uses a maintained **469e Linux engine** image
(`lacledeslan/gamesvr-ut99`). Read `MIGRATION.md` first — that image is the
engine only; **your** tuned config/mutators/maps/mapvote are the source of truth
and must be validated against it before you trust it.

This Dockerfile is the **alternative path**: build the container from the 469e
Linux engine yourself, so you can drop in *your* server files directly rather
than layering onto someone else's stock image. Often cleaner for a heavily-tuned
setup.

## Launch syntax (same as classic UT, confirmed for 469e)
```
ucc server <Map>.unr?game=Botpack.<GameType>?mutator=<Package.Class> \
    ini=UnrealTournament.ini log=server.log -nohomedir -lanplay
```
- `-lanplay` for LAN, `-nohomedir` to read config from the install dir.
- Chain mutators with extra `?mutator=` or comma-separate; your mapvote goes here.
- Enable web admin with `-adminconsole -http` plus the `[UWeb.WebServer]` /
  `[UTServerAdmin.UTServerAdmin]` settings in your ini.

## Linux engine notes (for the from-scratch build)
- Use the 469e Linux build's 64-bit binary `ucc-bin-amd64` (in `System64`),
  renamed/symlinked to `ucc-bin`. Simpler than the 32-bit path.
- If you use the 32-bit `ucc-bin`, the host/image needs the i386 libs:
  `dpkg --add-architecture i386 && apt-get install libc6-i386 libstdc++6:i386`.
- Mark the binary executable; run as a non-root user.
- Source of truth for the engine: github.com/OldUnreal/UnrealTournamentPatches
  (grab `OldUnreal-UTPatch469e-Linux-amd64.tar.bz2`).

## Open items
- The team-reporting mutator that feeds the voice bridge (separate task):
  hooks team changes + level transitions, pushes events over TCP (UnrealScript
  `TcpLink`).
- Confirm 469e match-logging settings so logs land in the synced `Stats/` folder.
