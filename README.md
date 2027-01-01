# CAN Log Analyzer

A small Python tool for automotive testing work. It parses candump-style
classic CAN and CAN FD logs, summarizes frame counts by CAN ID, measures
log duration, and flags unusually large timing gaps for a repeated ID.

CAN FD frames use the candump `ID##flags+data` form, where the flags digit
carries BRS and ESI. Payloads up to 64 bytes are accepted, and only the
valid CAN FD lengths (0-8, 12, 16, 20, 24, 32, 48, 64 bytes) pass. The
summary reports classic vs FD frame counts and the largest payload seen.
See `examples/canfd.log`.

Remote frames (`123#R8`) request a data frame and carry no payload, so the
number after `R` is the requested length. Error frames are SocketCAN
diagnostics written with the `0x20000000` flag in the ID field; the low ID
bits are an error-class mask (bus-off, no-ACK, controller, protocol and so
on) and the 8 data bytes carry detail such as controller state and the TX
and RX error counters. The summary counts remote and error frames apart
from data frames, breaks error frames down by class, and keeps them out of
the ID counts and gap detection, so a stream of remote requests cannot hide
a data frame that stopped arriving. See `examples/error-remote.log`.

For each data ID the summary also reports period statistics: mean, min and
max period, period range, and jitter (the standard deviation of the
periods). It estimates bus load from frame sizes: a classic standard-ID
frame counts as 47 + 8*DLC bits before bit stuffing, an extended ID adds
20 bits, a remote frame counts 47 bits with no data field, CAN FD uses a
54/58-bit overhead depending on payload size, and error frames count
nothing because they are not transmitted. Bit stuffing is not counted and
FD frames are charged at the nominal bitrate, so the load is an estimate.
The assumed bitrate defaults to 500 kbit/s and can be set with
`--bitrate`.

Reports export to CSV for spreadsheet work. `--format csv` writes one row
per data CAN ID (count, first/last time, period statistics, jitter, number
of flagged gaps, estimated bits and bus load), sorted by numeric ID.
`--format frames-csv` writes one row per frame in log order, covering
classic, CAN FD, remote and error frames; an error frame has no CAN ID, so
that cell is empty and its decoded error classes and controller states are
in their own columns, joined with `;`. Statistics that do not exist yet,
such as period values for an ID seen once, are empty cells rather than
`None`. The same exports are available from Python as `summary_to_csv()`
and `frames_to_csv()`. Without `--format`, the JSON summary is printed as
before.

`--format html` writes one standalone HTML report page (inline CSS, no
JavaScript, no external assets) that can be mailed or archived as-is. It
shows an overview (frame-type counts, duration, bus-load estimate), the
per-ID statistics table sorted by numeric ID, and a timing-gaps section
listing each flagged gap with its length as a multiple of the typical
period. Rows for IDs with flagged gaps are highlighted, and error-class
and remote-request sections appear when the log contains those frames.
Missing statistics read `n/a`. From Python this is `summary_to_html()`.

Three synthetic sample logs cover the common validation scenarios,
all sharing baseline IDs `0x100` (100 ms), `0x200` (200 ms) and
`0x300` (500 ms): `examples/normal-drive.log` is 2 s of clean
periodic traffic with no gaps and 0.3515 % estimated bus load;
`examples/missing-message.log` drops `0x100` from 0.6 s to 1.4 s,
which the analyzer flags as one 1.0 s gap against a 0.1 s typical
period; `examples/burst-traffic.log` adds `0x400` every 1 ms for
200 frames, lifting the estimated load to 9.2916 % with no gaps,
because a regular burst is busy, not late. The logs are generated
deterministically by `examples/generate_sample_logs.py` and the
tests pin them to the generator. See
[examples/README.md](examples/README.md).

## Why

Vehicle network validation often starts with a log file. Before opening a
heavy tool, it helps to answer simple questions quickly: which IDs appeared,
how often, and did any expected message stop arriving?

## Usage

```bash
python -m pip install -e .
can-log-analyzer examples/sample.log
can-log-analyzer examples/sample.log --format csv > report.csv
can-log-analyzer examples/sample.log --format frames-csv > frames.csv
can-log-analyzer examples/sample.log --format html > report.html
```

Example input:

```text
(1700000000.000000) can0 123#11223344
(1700000000.100000) can0 123#11223345
```

## Tests

```bash
python -m pytest -q
```

## Roadmap

Built slowly over 18 days, one real tested increment per day.
See [docs/ROADMAP.md](docs/ROADMAP.md).
