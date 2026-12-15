# BOMB ARENA — Multiplayer architecture

## Layers

```
GameScene / HudScene        draw + input (same for every mode)
        │
MatchController             roles: local (practice) · host · client
        │  uses lobby.net = { send(msg), onMessage(msg, from), snapshotMs? }
        ▼
Lobby  (room, players, ready, start, results)
  • OnlineLobby   — Supabase rooms + presence            [live]
  • LanLobby      — WebRTC, same contract                [Phase 2, done]
        │
Transport  (moves messages, proves who sent them)
  • SupabaseTransport — Realtime broadcast, ECDSA-signed, replay-checked   [live]
  • LanTransport      — WebRTC DataChannel (one channel per player)         [Phase 2, done]
```

## Transport contract

| Member | Meaning |
|---|---|
| `send(msg)` | Deliver `msg` to every other player in the room. |
| `onMessage = (msg, from) => {}` | Called for each accepted message. `from` is the sender's **proven** id (signature or the DataChannel it arrived on), never a field inside the message. |
| `close()` | Stop sending and receiving. |
| `snapshotMs` (optional) | Host snapshot interval the link can carry. Default 66 ms (online). LAN can use ~33 ms. |

## Lobby contract

`slots()`, `canStart()`, `start()`, `toggleReady()`, `setDifficulty(d)`, `attachMatch(ctl)`,
`submitResult(result)`, `leaveMatch()`, `leave()`, plus the fields `isHost`, `myId`, `code`,
`isPrivate`, `difficulty`, `net` and the callbacks `onChange`, `onStart(match)`, `onClosed(why)`.

## Trust model

* The host runs the only authoritative simulation (movement, bombs, explosions, collision,
  maths answers, deaths, winner). Clients send inputs only: `in`, `bomb`, `ans`.
* The host ignores input for players that are not in the match, and the transport decides
  `from`, so a client cannot act for another player.
* `start` and `snap` messages are accepted only from the host.
* Online results are saved by the database function `ba_submit_match_result` (host only,
  every player must be a room member, once per match).
* Known gap: a modified host can still lie about a winner. LAN matches will therefore be
  **unranked** (not sent to the leaderboard).

## Phase status

* Phase 0 — WebRTC proof of concept on two Android phones: **passed** (direct LAN, 0 % loss,
  works with the internet switched off; avg RTT ≈ 23 ms).
* Phase 1 — transport extracted from the online lobby, no behaviour change: **done**.
* Phase 2 — LOCAL WIFI mode: done (net/lan.js, net/lanUI.js).
  - Signalling by QR code or copy/paste (offer/answer, deflate + base64url). STUN only, no TURN.
  - One reliable, ordered DataChannel 'ba' per guest. Host snapshots every 33 ms.
  - Host accepts only hello / ready / in / bomb / ans from guests; the sender id is the channel
    owner, so a guest cannot speak for another player, start a match or send snapshots/results.
  - LAN matches are not ranked and never touch Supabase.
  - Tested in two headless browsers on one machine. Real two-phone test still required.
* Phase 3 — connection health: done.
  - Heartbeat every 1 s on both sides. Quiet for 2.5 s = "weak connection" bar; quiet for 15 s
    (or the WebRTC link fails/closes) = lost. Host in the background: guests are told, and wait 120 s.
  - A dropped player keeps their seat for 30 s (lobby and match). The host taps INVITE in the
    status bar, the player taps RECONNECT and scans: same seat, same robot, state resent in full
    (including an open maths question). A page reload can also rejoin: the secret rejoin token
    is kept in sessionStorage for 20 min and never sent to other guests.
  - A phone without the right token cannot take a seat during a match.
  - Leaving on purpose sends 'bye': no waiting, the player is removed (or out of the match) at once.
  - The host cannot be replaced: the match only exists on the host phone. If the host goes away,
    guests see CONNECTION LOST with RECONNECT / LEAVE.
  - Clear setup errors: no network on this phone; phones cannot reach each other (WiFi client
    isolation → use a phone hotspot, turn off VPN).
  - Lobby shows the link type (Direct WiFi / Direct via router) and the ping.
* Phase 4 — join with a room code (no scanning): done.
  - Host signed in + internet: CREATE ROOM also makes a private "beacon" room (code starts with L,
    6 characters, same ba_rooms / ba_room_players tables and Realtime rules; no schema change).
  - Guest types the code (LOCAL WIFI → JOIN ROOM). The WebRTC offer/answer travel over the
    room's private channel, signed with ECDSA like online play; the guest only accepts offers
    from the room's host account, the host only accepts answers from the account it sent the
    offer to. Game traffic stays phone-to-phone on the WiFi.
  - If the link drops, a guest with a code reconnects by itself (up to 60 s), no scanning.
  - Online JOIN refuses L codes; online codes never start with L.
  - The host keeps the beacon room alive every 10 min; it is cancelled when the host leaves.
  - Internet is needed only while a phone connects. Without internet (or without an account),
    QR / copy-paste still works.
  - Also fixed: a tap on an HTML panel no longer reaches the game screen underneath.

