# Porting your tuned UT99 server (read this before trusting any container)

You fine-tuned your server heavily over the years. The containerized server in
`docker-compose.yml` uses a maintained **469e engine image** — but that is only
the *engine*. It is **not** your server, and it will **not** behave like your
server until your own configuration, mutators, maps, and mapvote are layered on
and verified. Your existing setup is the **source of truth**; the container is
**unproven** until a side-by-side check says otherwise.

## What "your tuning" actually is
Most of it lives in files you can carry over:
- `System\UnrealTournament.ini` (and any `serverN.ini`) — game rules, mutator and
  package load lines (`ServerActors`, `ServerPackages`), web admin, netspeed, etc.
- Your mutator packages (`.u`) and their `.int` files.
- Your mapvote configuration and its package.
- Your custom maps.

Some of it may **not** be a clean drop-in — engine-level `.ini` settings, exact
package versions, or load order. That's the part to watch.

## Two paths — pick after you've seen your real files
1. **Stock engine + your files (current compose).** Mount your maps, packages,
   and tuned `.ini` onto the 469e engine image and launch with your command.
   Fast, but risk: the engine image's defaults/paths may not match yours.
2. **Build from YOUR server (see ../Dockerfile).** Containerize *your* actual
   System folder on the 469e Linux engine, so it's literally your server in a
   box — not a similar one. Usually the safer choice for a heavily-tuned setup.

## Validation checklist (before this replaces anything)
- [ ] Get your CURRENT working server's `System` folder into the repo (or let it
      be read) — every `.ini`, mutator, mapvote config, and map list.
- [ ] Diff the engine image's stock `UnrealTournament.ini` against yours; carry
      over every setting you changed.
- [ ] Confirm `ServerActors`/`ServerPackages` load your mutators + mapvote.
- [ ] Boot the container and verify: same maps, same gametypes, same mutators,
      same mapvote behavior, same feel as your real server.
- [ ] Only then pin the image to a digest and treat it as canonical.

Until every box is checked, the container is a candidate, not a replacement.
