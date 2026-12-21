# v3.3.0-rc.1 manual integration test

These steps use the candidate on a trusted private LAN. Do not enable router
port forwarding or expose Atlas to the public internet.

## Host PC

1. Extract `Oblivion-Atlas-v3.3.0-rc.1-Windows-x64.zip` into a new folder.
2. Start `Start Atlas.cmd` and open the displayed localhost address.
3. Confirm the About/version text is `3.3.0-rc.1` and test mode is off.
4. Start classic Steam Oblivion and load a save.
5. In Atlas, open Settings → Second PC → Start sharing. Record the displayed
   private-LAN URL and one-time code.
6. From the release-source checkout, capture telemetry while testing:

```powershell
.\tools\rc1_capture_telemetry.ps1 -BaseUrl "http://HOST-IP:8765" -Seconds 300
```

Replace `HOST-IP` with the host's private IPv4 address. Keep the output CSV
private.

## Intel NUC / client PC

1. Connect to the same trusted private network.
2. Open the host's displayed URL in a browser; do not use a public address.
3. Enter the one-time pairing code and select the same character.
4. Confirm the live marker appears, moves after the player moves, and its
   heading changes when the player turns.
5. Close Oblivion normally. Confirm the client changes to disconnected/stale
   rather than retaining a valid moving position.
6. Relaunch Oblivion, load the save, and confirm telemetry reconnects without
   restarting Atlas.
7. Open a second client tab and confirm both clients receive the same sequence,
   worldspace, position, and freshness values.
8. Stop sharing, then verify the old client is rejected. Start sharing again
   with a new code and verify only the new code pairs.

Record both operating systems, Atlas version, network type, observed latency,
snapshot age, reconnect time, and any errors. Return the summarized results
before changing any production installation.
