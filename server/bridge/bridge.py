"""
LAN voice bridge -- moves Mumble users into team channels from live UT game state.

  UT99 server mutator --(TCP line protocol)--> this bridge --(Ice)--> Mumble server

Protocol (newline-terminated, sent by the mutator):
  TEAM <teamindex> <player name...>   player is on team N (0-3); name is the line remainder
  LEFT <player name...>               player disconnected
  LOBBY                               match ended / level change: pull everyone to the Lobby
  HELLO                               sent once by the mutator on connect

Team index -> channel: 0=Red 1=Blue 2=Green 3=Gold; anything else -> Lobby.

Read-only mirror + anti-spy: the bridge re-asserts every player's correct channel on a
timer, so a player who manually drags themselves elsewhere in Mumble gets moved back.

Identity: a player's UT name must equal their Mumble username for matching to work.
The launcher sets the UT in-game name = screen name, so launch Mumble with the same name.

Run modes:
  --dry-run  parse + route + log intended moves; no Ice/Mumble needed (test the mutator
             protocol end-to-end before Mumble is wired up)
  (default)  connect to Mumble over Ice and actually move users

Logic in this file (parse_line, TeamRouter, Bridge.feed_line) is covered by a headless
test; the MumbleIceController is the only part that needs a live Mumble + zeroc-ice.
"""

import os
import sys
import time
import socket
import threading

LOBBY = "Lobby"
TEAM_CHANNELS = {0: "Red", 1: "Blue", 2: "Green", 3: "Gold"}


def channel_for_team(team):
    return TEAM_CHANNELS.get(team, LOBBY)


def log(msg):
    print(time.strftime("%H:%M:%S "), msg, flush=True)


# --------------------------------------------------------------------------
# Pure routing logic (no Ice) -- headlessly testable.
# --------------------------------------------------------------------------

def parse_line(line):
    """Return (kind, name, team) or None."""
    line = line.strip()
    if not line:
        return None
    head, _, rest = line.partition(" ")
    cmd = head.upper()
    if cmd == "TEAM":
        num, _, name = rest.partition(" ")
        name = name.strip()
        if not name:
            return None
        try:
            team = int(num)
        except ValueError:
            return None
        return ("team", name, team)
    if cmd == "LEFT":
        name = rest.strip()
        return ("left", name, None) if name else None
    if cmd == "LOBBY":
        return ("lobby", None, None)
    if cmd == "HELLO":
        return ("hello", None, None)
    return None


class TeamRouter:
    """Tracks each player's team and computes their target voice channel."""

    def __init__(self):
        self.team_of = {}     # player name -> team index

    def target_channel(self, name):
        t = self.team_of.get(name)
        return channel_for_team(t) if t is not None else LOBBY

    def all_targets(self):
        return {name: self.target_channel(name) for name in self.team_of}

    def handle(self, event):
        """Apply an event; return list of (name, channel) moves to enact now."""
        kind, name, team = event
        if kind == "team":
            self.team_of[name] = team
            return [(name, self.target_channel(name))]
        if kind == "left":
            self.team_of.pop(name, None)
            return []
        if kind == "lobby":
            names = list(self.team_of.keys())
            self.team_of.clear()          # new level will re-assign teams
            return [(n, LOBBY) for n in names]
        return []


# --------------------------------------------------------------------------
# Controllers: where moves actually go.
# --------------------------------------------------------------------------

class DryRunController:
    def move(self, name, channel):
        log("[dry-run] move %r -> %s" % (name, channel))


class MumbleIceController:
    """Talks to the Mumble server over ZeroC Ice. Isolated so the rest stays testable.

    Requires: pip install zeroc-ice  AND a Murmur.ice slice matching your server version.
    Enable Ice in mumble-server.ini (ice=... + icesecretwrite); the secret here must match.
    """

    def __init__(self, host, port, secret, server_id, slice_path):
        import Ice  # lazy import so --dry-run works without zeroc-ice installed
        props = Ice.createProperties()
        props.setProperty("Ice.ImplicitContext", "Shared")
        idata = Ice.InitializationData()
        idata.properties = props
        self.comm = Ice.initialize(idata)
        if secret:
            self.comm.getImplicitContext().put("secret", secret)
        Ice.loadSlice("", ["-I" + Ice.getSliceDir(), slice_path])
        import Murmur
        base = self.comm.stringToProxy("Meta:tcp -h %s -p %d" % (host, port))
        self.meta = Murmur.MetaPrx.checkedCast(base)
        self.server = self.meta.getServer(server_id)
        self._chan = {}
        self._refresh_channels()

    def _refresh_channels(self):
        self._chan = {c.name: c.id for c in self.server.getChannels().values()}

    def move(self, name, channel):
        try:
            if channel not in self._chan:
                self._refresh_channels()
            target = self._chan.get(channel)
            if target is None:
                log("channel %r not found in Mumble -- create it (see CHANNELS.md)" % channel)
                return
            for state in self.server.getUsers().values():
                if state.name == name and state.channel != target:
                    state.channel = target
                    self.server.setState(state)
                    log("moved %r -> %s" % (name, channel))
                    return
        except Exception as e:
            log("Ice move failed for %r -> %s: %s" % (name, channel, e))


# --------------------------------------------------------------------------
# TCP server (receives mutator events) + re-assert timer.
# --------------------------------------------------------------------------

class Bridge:
    def __init__(self, controller, reassert_seconds=4.0):
        self.router = TeamRouter()
        self.controller = controller
        self.reassert_seconds = reassert_seconds
        self.lock = threading.Lock()

    def feed_line(self, line):
        event = parse_line(line)
        if not event:
            return
        if event[0] == "hello":
            log("mutator connected")
            return
        with self.lock:
            moves = self.router.handle(event)
        for name, channel in moves:
            self.controller.move(name, channel)

    def reassert_loop(self):
        while True:
            time.sleep(self.reassert_seconds)
            with self.lock:
                targets = self.router.all_targets()
            for name, channel in targets.items():
                self.controller.move(name, channel)

    def serve(self, host, port):
        threading.Thread(target=self.reassert_loop, daemon=True).start()
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((host, port))
        srv.listen(1)
        log("bridge listening for the mutator on %s:%d" % (host, port))
        while True:
            conn, addr = srv.accept()
            log("mutator connection from %s" % (addr,))
            threading.Thread(target=self._handle_conn, args=(conn,), daemon=True).start()

    def _handle_conn(self, conn):
        buf = b""
        with conn:
            while True:
                data = conn.recv(4096)
                if not data:
                    break
                buf += data
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    self.feed_line(line.decode("utf-8", "replace"))
        log("mutator disconnected")


def build_controller():
    if "--dry-run" in sys.argv:
        log("DRY RUN: no Mumble connection; intended moves are logged only")
        return DryRunController()
    return MumbleIceController(
        host=os.environ.get("MUMBLE_ICE_HOST", "127.0.0.1"),
        port=int(os.environ.get("MUMBLE_ICE_PORT", "6502")),
        secret=os.environ.get("MUMBLE_ICE_SECRET", ""),
        server_id=int(os.environ.get("MUMBLE_SERVER_ID", "1")),
        slice_path=os.environ.get("MURMUR_SLICE", "/usr/share/ice/slice/Murmur/Murmur.ice"),
    )


def main():
    host = os.environ.get("BRIDGE_HOST", "0.0.0.0")
    port = int(os.environ.get("BRIDGE_PORT", "7799"))
    reassert = float(os.environ.get("REASSERT_SECONDS", "4"))
    Bridge(build_controller(), reassert).serve(host, port)


if __name__ == "__main__":
    main()
