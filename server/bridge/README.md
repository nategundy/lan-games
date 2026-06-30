# Voice bridge

Moves Mumble users into team channels based on live UT game state. The UT99
server-side mutator (see `../ut99/mutator`) streams events here over TCP; this
bridge moves the matching Mumble user over Ice.

```
UT99 mutator --(TCP line protocol :7799)--> bridge --(Ice :6502)--> Mumble
```

## Protocol (newline-terminated, from the mutator)
- `TEAM <teamindex> <player name...>` — player is on team N; name is the line remainder
- `LEFT <player name...>` — player disconnected
- `LOBBY` — match ended / level change: everyone to the Lobby
- `HELLO` — sent once on connect

Team index → channel: `0=Red 1=Blue 2=Green 3=Gold`; anything else → `Lobby`.

## Behavior
- Moves a player the moment their team changes (within the mutator's poll interval).
- **Re-asserts** every player's correct channel every few seconds, so manually
  dragging yourself elsewhere in Mumble just bounces back (the anti-spy guarantee).
- On `LOBBY`, pulls everyone to the Lobby and clears team state; the next map's
  TEAM events route them back out.

## Identity
A player's UT name must equal their Mumble username. The launcher already sets the
UT in-game name = screen name, so launch the Mumble client with that same name.

## Run it
Test the protocol with no Mumble needed:
```
python bridge.py --dry-run        # logs intended moves; point the mutator at :7799
```
Live (needs zeroc-ice + a Murmur.ice slice; via Docker it's built for you):
```
MUMBLE_ICE_SECRET=... MURMUR_SLICE=/slice/Murmur.ice python bridge.py
```

## Env vars
`BRIDGE_HOST` (0.0.0.0), `BRIDGE_PORT` (7799), `REASSERT_SECONDS` (4),
`MUMBLE_ICE_HOST` (127.0.0.1), `MUMBLE_ICE_PORT` (6502), `MUMBLE_ICE_SECRET`
(must match `icesecretwrite` in mumble-server.ini), `MUMBLE_SERVER_ID` (1),
`MURMUR_SLICE` (path to the Murmur.ice slice).

## Open items (need a live stack to finish)
- Provide a `Murmur.ice` slice matching your Mumble version (mount it; compose
  expects `./bridge/Murmur.ice`).
- Confirm the Ice connection + secret against your running Mumble.
- The channels (Lobby/Red/Blue/Green/Gold) must exist on the server first
  (see ../mumble/CHANNELS.md).
