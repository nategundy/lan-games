# Off-grid server launcher (native Windows)
#
# Runs the same stack as the TrueNAS VM, but natively on a spare Windows AIO for
# events with no internet. ZeroTier is NOT used off-grid -- machines find each
# other over a plain switch with static IPs, so this script only starts the
# game + voice servers. Profiles/Demos/Stats sync back via Syncthing once the
# box is online again.
#
# Edit the paths below, then run in an elevated PowerShell:  .\start-offgrid.ps1

$ErrorActionPreference = "Stop"

# --- Paths (EDIT THESE) ---------------------------------------------------
$UTSystem   = "C:\LANgames\UT99\System"          # UT99 install (System folder)
$MumbleExe  = "C:\Program Files\Mumble\mumble-server.exe"   # TODO: confirm path
$MumbleIni  = "C:\LANgames\server\mumble-server.ini"        # a Windows copy of the ini
$DemosDir   = "C:\LANgames\Demos"

# --- UT99 dedicated server ------------------------------------------------
# TODO: confirm the 469e Windows dedicated-server command (ucc.exe server ...).
Write-Host "Starting UT99 dedicated server..."
# Start-Process -FilePath "$UTSystem\ucc.exe" `
#   -ArgumentList 'server','CTF-Coret.unr?game=Botpack.CTFGame','-nohomedir' `
#   -WorkingDirectory $UTSystem
Write-Host "  (TODO: uncomment and set the ucc.exe server command above)"

# --- Mumble server --------------------------------------------------------
Write-Host "Starting Mumble server..."
if (Test-Path $MumbleExe) {
    Start-Process -FilePath $MumbleExe -ArgumentList "-ini","`"$MumbleIni`""
} else {
    Write-Host "  Mumble server not found at $MumbleExe (TODO: install / fix path)"
}

# --- Demo trash purge (same 90-day job as the always-on server) -----------
Write-Host "Purging old demo trash..."
python "$PSScriptRoot\..\purge_trash.py" $DemosDir

Write-Host "Off-grid server up. Clients connect to this machine's static IP."
