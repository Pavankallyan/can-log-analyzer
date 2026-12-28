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

## Why

Vehicle network validation often starts with a log file. Before opening a
heavy tool, it helps to answer simple questions quickly: which IDs appeared,
how often, and did any expected message stop arriving?

## Usage

```bash
python -m pip install -e .
can-log-analyzer examples/sample.log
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
