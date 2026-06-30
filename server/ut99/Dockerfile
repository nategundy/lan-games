# UT99 dedicated server (OldUnreal 469e, Linux) -- build from YOUR server.
#
# This is the ALTERNATIVE to the maintained `lacledeslan/gamesvr-ut99` image
# (see ../docker-compose.yml and MIGRATION.md). Use this path to containerize
# YOUR own tuned server rather than layering onto a stock engine.
#
# The engine + your content are mounted/copied in at deploy time; nothing here
# is committed to the repo. Engine source:
#   github.com/OldUnreal/UnrealTournamentPatches  (Linux-amd64 469e tarball)

FROM debian:12-slim

# Runtime libs for the engine. The 64-bit ucc-bin-amd64 needs little; if you use
# the 32-bit ucc-bin instead, add the i386 libraries (commented below).
RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates libstdc++6 \
    && rm -rf /var/lib/apt/lists/*
# 32-bit path only:
# RUN dpkg --add-architecture i386 && apt-get update && \
#     apt-get install -y --no-install-recommends libc6-i386 libstdc++6:i386 && \
#     rm -rf /var/lib/apt/lists/*

WORKDIR /ut99/System

# Your server (engine + your System/Maps) is mounted at /ut99 (see compose),
# so it is NOT baked in here. Use the 64-bit binary: rename/symlink
# System64/ucc-bin-amd64 -> ucc-bin and ensure it's executable.
#
# Launch your server -- set YOUR map, gametype, and mapvote mutator:
CMD ["sh", "-c", "./ucc-bin server CTF-Coret.unr?game=Botpack.CTFGame?mutator=YOURMAPVOTE.YourClass ini=UnrealTournament.ini log=server.log -nohomedir -lanplay"]
