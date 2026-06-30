//=============================================================================
// LANVoiceLink -- TCP client that streams game-state events to the voice bridge.
// Part of the LANVoiceBridge package. Target: OldUnreal UT99 469e.
//
// UNTESTED until compiled (ucc make) and run on a real server. Verify engine
// API names against your build; this is the iterate-on-hardware piece.
//=============================================================================
class LANVoiceLink extends TcpLink;

var string BridgeHost;
var int    BridgePort;
var bool   bConnected;
var IpAddr RemoteAddr;

function Init(string Host, int Port)
{
    BridgeHost  = Host;
    BridgePort  = Port;
    LinkMode    = MODE_Line;
    ReceiveMode = RMODE_Event;
    Resolve(BridgeHost);
}

event Resolved(IpAddr Addr)
{
    RemoteAddr = Addr;
    RemoteAddr.Port = BridgePort;
    BindPort();
    if (Open(RemoteAddr))
        Log("LANVoiceLink: connecting to " $ BridgeHost $ ":" $ BridgePort, 'LANVoiceBridge');
}

// NOTE: Resolve() does DNS. For a dotted IP like 127.0.0.1 most builds resolve it
// fine; if not, use StringToIpAddr() to fill RemoteAddr directly instead.
event ResolveFailed()
{
    Log("LANVoiceLink: resolve failed for " $ BridgeHost $ " -- retrying", 'LANVoiceBridge');
    SetTimer(5.0, false);
}

event Timer()
{
    Resolve(BridgeHost);   // retry connect
}

event Opened()
{
    bConnected = true;
    SendLine("HELLO");
}

event Closed()
{
    bConnected = false;
    SetTimer(5.0, false);  // reconnect shortly
}

function SendLine(string S)
{
    if (bConnected)
        SendText(S $ Chr(10));
}

defaultproperties
{
    BridgeHost="127.0.0.1"
    BridgePort=7799
}
