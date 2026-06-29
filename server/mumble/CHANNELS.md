# Mumble channel layout & voice routing

## Channels
Create these once, as admin, from any Mumble client connected to the server
(right-click the root channel -> Add). They persist in the server database.

```
lan-games (root)         <- the Lobby: everyone lands here
  ├─ Red
  ├─ Blue
  ├─ Green
  └─ Gold
```

The root channel doubles as the Lobby. No separate "Lobby" child is needed.

## How players move between channels
Players never pick a channel by hand during a UT match -- the bridge does it,
keeping voice a read-only mirror of the game:

- **UT, live:** the server-side mutator reports each player's team to the bridge,
  which moves that player's Mumble client into Red/Blue/Green/Gold to match.
  Team switches mid-match follow within a second or two.
- **Re-assert:** the bridge re-syncs everyone to their true team on a timer
  (every few seconds), so manually dragging yourself to another channel just
  bounces back. This is the anti-"audio spy" guarantee.
- **Map vote / match end:** on level transition the bridge pulls everyone back to
  the Lobby for the vote, then team events on the next map move them out again.
- **AoE2:** no live hook exists, so teams are set per match. Map AoE2 team numbers
  1-4 to Red/Blue/Green/Gold; a free-for-all ("-"/no team) stays in the Lobby.
  Either the host drops people into channels at match start, or players self-select
  the channel matching their lobby team number.

## Push-to-talk
PTT is a **global Mumble hotkey**, not a UT bind -- it works in both games and
in the Lobby. Set it once in Mumble on the golden image: Configure -> Settings ->
Shortcuts -> add "Push-to-Talk" = mouse thumb button (Mouse4). Because it lives in
Mumble, the per-player UT profile swap never touches it and it can't drift.
Reserve that same thumb button in the UT keybind template so UT doesn't bind it.

## Permissions
On the golden image, players connect as ordinary users with **no move/admin
rights** -- only the bridge (and you) can move people. That's what makes the
read-only/re-assert model hold.
