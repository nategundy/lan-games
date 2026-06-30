//=============================================================================
// LANVoiceBridge -- server-side mutator. Polls player teams + match state and
// streams events to the Python voice bridge, which moves Mumble users into the
// matching team channel. Read-only mirror of the game (see ../../bridge).
//
// Target: OldUnreal UT99 469e. UNTESTED until compiled and run.
// Verify against YOUR build: Level.PawnList / Pawn.NextPawn, PlayerReplicationInfo
// fields (PlayerName, Team, bIsSpectator), and GameInfo.bGameEnded. Uses dynamic
// arrays (a 469 UnrealScript feature); if your toolchain rejects them, switch to
// fixed-size arrays with length counters.
//=============================================================================
class LANVoiceBridge extends Mutator config(LANVoiceBridge);

var config string BridgeHost;
var config int    BridgePort;
var config float  PollSeconds;

var LANVoiceLink Link;
var bool bSentLobby;

struct SeenPlayer
{
    var string PName;
    var int    Team;
};
var array<SeenPlayer> LastSeen;

function PostBeginPlay()
{
    Super.PostBeginPlay();

    if (BridgeHost == "")   BridgeHost = "127.0.0.1";
    if (BridgePort == 0)    BridgePort = 7799;
    if (PollSeconds <= 0.0) PollSeconds = 2.0;

    Link = Spawn(class'LANVoiceLink');
    Link.Init(BridgeHost, BridgePort);

    SetTimer(PollSeconds, true);
}

function Timer()
{
    PollState();
}

function PollState()
{
    local Pawn P;
    local PlayerReplicationInfo PRI;
    local array<SeenPlayer> Current;
    local SeenPlayer SP;
    local int i, j;
    local bool bFound;

    if (Link == None || !Link.bConnected)
        return;

    // Match over (scoreboard / map vote): pull everyone to the lobby, once.
    if (Level.Game != None && Level.Game.bGameEnded)
    {
        if (!bSentLobby)
        {
            Link.SendLine("LOBBY");
            bSentLobby = true;
            LastSeen.Length = 0;
        }
        return;
    }
    bSentLobby = false;

    // Snapshot current players + teams.
    for (P = Level.PawnList; P != None; P = P.NextPawn)
    {
        PRI = P.PlayerReplicationInfo;
        if (PRI == None || PRI.bIsSpectator)
            continue;
        SP.PName = PRI.PlayerName;
        SP.Team  = PRI.Team;
        Current[Current.Length] = SP;     // append
    }

    // New players / team changes -> TEAM events.
    for (i = 0; i < Current.Length; i++)
    {
        bFound = false;
        for (j = 0; j < LastSeen.Length; j++)
        {
            if (LastSeen[j].PName == Current[i].PName)
            {
                bFound = true;
                if (LastSeen[j].Team != Current[i].Team)
                    Link.SendLine("TEAM " $ Current[i].Team $ " " $ Current[i].PName);
                break;
            }
        }
        if (!bFound)
            Link.SendLine("TEAM " $ Current[i].Team $ " " $ Current[i].PName);
    }

    // Players who vanished -> LEFT events.
    for (j = 0; j < LastSeen.Length; j++)
    {
        bFound = false;
        for (i = 0; i < Current.Length; i++)
            if (Current[i].PName == LastSeen[j].PName) { bFound = true; break; }
        if (!bFound)
            Link.SendLine("LEFT " $ LastSeen[j].PName);
    }

    LastSeen = Current;
}

function Destroyed()
{
    // Level tearing down (travel): make sure everyone returns to the lobby.
    if (Link != None && Link.bConnected)
        Link.SendLine("LOBBY");
    Super.Destroyed();
}

defaultproperties
{
    BridgeHost="127.0.0.1"
    BridgePort=7799
    PollSeconds=2.0
}
