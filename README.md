# CAN Log Analyzer

A small Python tool for automotive testing work. It parses candump-style
classic CAN and CAN FD logs, summarizes frame counts by CAN ID, measures
log duration, and flags unusually large timing gaps for a repeated ID.

CAN FD frames use the candump `ID##flags+data` form, where the flags digit
carries BRS and ESI. Payloads up to 64 bytes are accepted, and only the
valid CAN FD lengths (0-8, 12, 16, 20, 24, 32, 48, 64 bytes) pass. The
summary reports classic vs FD frame counts and the largest payload seen.
See `examples/canfd.log`.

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
