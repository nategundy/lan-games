# LANVoiceBridge mutator

Server-side UT99 mutator that streams live team/match state to the Python voice
bridge (`../../bridge`). Package name: **LANVoiceBridge** (folder must be named
`LANVoiceBridge` with a `Classes/` subfolder, UnrealScript convention).

> Target: OldUnreal UT99 **469e**. This code is **untested until compiled and run**
> on a real server — it's the iterate-on-hardware piece. Verify the engine API it
> uses (`Level.PawnList`, `PlayerReplicationInfo.PlayerName/Team/bIsSpectator`,
> `GameInfo.bGameEnded`) against your build.

## What it does
Every `PollSeconds`, it snapshots each player's team and sends the bridge:
- `TEAM <n> <name>` when a player appears or switches teams,
- `LEFT <name>` when a player disappears,
- `LOBBY` once when the match ends (scoreboard / map vote) and on level teardown.

It does **not** replicate anything to clients — it's server-only and read-only
with respect to the game.

## Build
From your UT `System` folder, with the package source at `../LANVoiceBridge/Classes/*.uc`:
```
ucc make
```
Add `EditPackages=LANVoiceBridge` under `[Editor.EditorEngine]` in
`UnrealTournament.ini` first so the compiler picks it up. Output is
`System\LANVoiceBridge.u`.

## Enable on the server
1. Add it as a mutator on the launch command:
   `...?game=Botpack.TeamGamePlus?mutator=LANVoiceBridge.LANVoiceBridge`
   (chain it after your mapvote with another `?mutator=`).
2. Make sure the package loads server-side: `ServerPackages=LANVoiceBridge` under
   `[Engine.GameEngine]` in the server ini.
3. Config goes in `LANVoiceBridge.ini` (created on first run):
   ```
   [LANVoiceBridge.LANVoiceBridge]
   BridgeHost=127.0.0.1
   BridgePort=7799
   PollSeconds=2.000000
   ```

## Notes / likely fixes when you compile
- Dynamic arrays (`array<SeenPlayer>`) rely on 469's UnrealScript. If rejected,
  switch to fixed arrays sized to max players with a length counter.
- If `Resolve("127.0.0.1")` fails, fill the address with `StringToIpAddr()` instead.
- Confirm `bGameEnded` is the right end-of-match flag for your gametypes; if not,
  detect the game's end state another way (e.g. a `GameEnded`/`MatchOver` state).
