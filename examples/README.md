# Sample logs

Three synthetic candump logs, one per common validation scenario.
IDs and payloads are made up for this project, not taken from any
OEM database; the payload bytes are counters and ramps so values
visibly change frame to frame. Regenerate them any time with:

```bash
python3 examples/generate_sample_logs.py
```

The generator is deterministic and the tests check that the
committed logs match it byte for byte, so the numbers below cannot
silently drift away from the files.

All three logs share the same baseline IDs: `0x100` every 100 ms
(8 bytes), `0x200` every 200 ms (4 bytes) and `0x300` every 500 ms
(2 bytes), on `can0`, starting at epoch 1700000000.000000.

## normal-drive.log

2 s of clean periodic traffic: 37 frames (`0x100` x21, `0x200` x11,
`0x300` x5), no flagged gaps, zero jitter on every ID, estimated
bus load 0.3515 % at the default 500 kbit/s.

```bash
can-log-analyzer examples/normal-drive.log
```

## missing-message.log

The same 2 s schedule, but `0x100` stops after 0.5 s and returns
at 1.5 s while the other IDs keep arriving: 28 frames, and one
flagged gap, 1.0 s for `0x100` against a typical period of 0.1 s.
This is the "expected message stopped arriving" case from the main
README. Note the limit: a message that never returns produces no
gap to measure, so catching that case needs an expected-ID list
(roadmap Day 14).

```bash
can-log-analyzer examples/missing-message.log --format html > report.html
```

The HTML report highlights the `0x100` row and lists the gap as
10.0x its typical period.

## burst-traffic.log

0.5 s of baseline traffic plus `0x400` every 1 ms from 0.200 s to
0.399 s: 211 frames, 200 of them the burst ID. The burst is
perfectly regular, so no gaps are flagged, but it dominates the
bus: estimated load 9.2916 % overall, 8.88 % from `0x400` alone,
against 0.3515 % for the normal-drive log. At 500 kbit/s an 8-byte
classic frame takes about 0.222 ms before bit stuffing, so a 1 ms
spacing is busy but physically possible.

```bash
can-log-analyzer examples/burst-traffic.log --format csv
```

## Smaller format examples

- `sample.log`: four frames, the minimal input from the main README.
- `canfd.log`: classic and CAN FD frames, including a 32-byte payload.
- `error-remote.log`: a remote request and SocketCAN error frames
  (controller warning, bus-off, restarted).
