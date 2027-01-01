#!/usr/bin/env python3
"""Generate the three synthetic sample logs in this directory.

The logs are deterministic: running this script always rewrites
normal-drive.log, missing-message.log and burst-traffic.log with the
same bytes, so the tests can check the committed files against the
generator and catch accidental edits.

IDs and payloads are synthetic. They are not taken from any OEM
database (DBC); signal decoding arrives later in the roadmap. The
payload bytes are simple counters and ramps so a reader can see a
value change from frame to frame without a database.

Scenarios
---------
normal-drive.log
    Three periodic IDs for 2 s: 0x100 every 100 ms, 0x200 every
    200 ms and 0x300 every 500 ms. No gaps, near-zero jitter.

missing-message.log
    The same schedule, but 0x100 stops after 0.5 s and only returns
    at 1.5 s while the other IDs keep arriving. The analyzer flags
    one 1.0 s gap for 0x100 (typical period 0.1 s). A message that
    never returns cannot be flagged this way, because there is no
    later frame to measure a gap against; catching that case needs
    an expected-ID list (Day 14 in the roadmap).

burst-traffic.log
    The same baseline IDs for 0.5 s, plus 0x400 every 1 ms from
    0.200 s to 0.399 s (200 frames). At 500 kbit/s an 8-byte classic
    frame occupies about 0.222 ms before bit stuffing, so a 1 ms
    spacing is busy but physically possible, and the estimated bus
    load is far above the normal-drive log.
"""

from pathlib import Path

BASE_EPOCH_US = 1_700_000_000_000_000  # 1700000000.000000
MS = 1_000  # microseconds per millisecond


def _payload(counter, length):
    """Counter in byte 0, then a simple ramp, so frames differ visibly."""
    return bytes((counter + 16 * i) & 0xFF for i in range(length))


def _periodic(can_id, period_ms, duration_ms, length, skip=None):
    frames = []
    counter = 0
    for t_ms in range(0, duration_ms + 1, period_ms):
        if skip is None or not skip(t_ms):
            frames.append((t_ms * MS, can_id, _payload(counter, length)))
        counter += 1
    return frames


def _baseline(duration_ms, skip_100=None):
    return (
        _periodic(0x100, 100, duration_ms, 8, skip=skip_100)
        + _periodic(0x200, 200, duration_ms, 4)
        + _periodic(0x300, 500, duration_ms, 2)
    )


def _render(frames):
    lines = []
    for offset_us, can_id, data in sorted(frames):
        ts_us = BASE_EPOCH_US + offset_us
        lines.append(
            f"({ts_us // 1_000_000}.{ts_us % 1_000_000:06d}) "
            f"can0 {can_id:03X}#{data.hex().upper()}"
        )
    return "\n".join(lines) + "\n"


def normal_drive():
    return _render(_baseline(2000))


def missing_message():
    # 0x100 is absent from 0.6 s to 1.4 s inclusive (9 frames dropped);
    # it returns at 1.5 s, which is what makes the 1.0 s gap measurable.
    return _render(_baseline(2000, skip_100=lambda t_ms: 600 <= t_ms <= 1400))


def burst_traffic():
    burst = [
        (t_ms * MS, 0x400, _payload(i, 8))
        for i, t_ms in enumerate(range(200, 400))
    ]
    return _render(_baseline(500) + burst)


SAMPLE_LOGS = {
    "normal-drive.log": normal_drive,
    "missing-message.log": missing_message,
    "burst-traffic.log": burst_traffic,
}


def main():
    here = Path(__file__).resolve().parent
    for name, build in SAMPLE_LOGS.items():
        (here / name).write_text(build())
        print(f"wrote {name}")


if __name__ == "__main__":
    main()
