"""
purge_trash.py -- delete soft-deleted demos older than 90 days.

Runs on the always-on server as a daily job (cron on the Linux VM, or a
Scheduled Task on the off-grid Windows box). The launcher only ever does the
soft-delete (move to .trash) and restore; this script does the final cleanup so
it happens even when nobody is logged in.

Matches the launcher's trash format exactly:
    <demos_dir>/.trash/<player>/<file>.dem
    <demos_dir>/.trash/<player>/<file>.dem.json   -> {"deleted": <epoch seconds>}

Usage:
    python purge_trash.py /path/to/Demos
    python purge_trash.py            # uses $LAN_DEMOS_DIR
"""

import os
import sys
import json
import time

TRASH_DAYS = 90


def purge(demos_dir):
    root = os.path.join(demos_dir, ".trash")
    if not os.path.isdir(root):
        print("No .trash folder at", root, "- nothing to do.")
        return 0

    cutoff = time.time() - TRASH_DAYS * 86400
    removed = 0
    for user in os.listdir(root):
        udir = os.path.join(root, user)
        if not os.path.isdir(udir):
            continue
        for f in os.listdir(udir):
            if not f.lower().endswith(".dem"):
                continue
            meta = os.path.join(udir, f + ".json")
            deleted = 0
            try:
                with open(meta, "r", encoding="utf-8") as mf:
                    deleted = json.load(mf).get("deleted", 0)
            except (OSError, ValueError):
                deleted = 0
            if deleted and deleted < cutoff:
                for p in (os.path.join(udir, f), meta):
                    try:
                        os.remove(p)
                    except OSError as e:
                        print("Could not remove", p, "-", e)
                removed += 1
                print("Purged", os.path.join(user, f))
    print("Done. Purged", removed, "demo(s) older than", TRASH_DAYS, "days.")
    return removed


def main():
    demos_dir = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("LAN_DEMOS_DIR")
    if not demos_dir:
        print("Provide the Demos folder: python purge_trash.py /path/to/Demos")
        print("(or set the LAN_DEMOS_DIR environment variable)")
        sys.exit(1)
    purge(demos_dir)


if __name__ == "__main__":
    main()
