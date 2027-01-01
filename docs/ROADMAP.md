# 18-Day Build Plan

Goal: turn CAN Log Analyzer into a strong automotive testing portfolio project,
built slowly with one real, tested increment per day. No filler commits.

## Week 1: Core CAN analysis
- Day 1: candump parser, timing summary, CLI, tests (done Dec 26, 2026)
- Day 2: CAN FD frame support (up to 64 bytes) + tests (done Dec 27, 2026)
- Day 3: Error frame and remote frame handling + tests (done Dec 28, 2026)
- Day 4: Per-ID statistics: period mean/min/max, jitter, bus load estimate (done Dec 29, 2026)
- Day 5: CSV report export + tests (done Dec 30, 2026)
- Day 6: HTML report with ID table and gap highlights (done Dec 31, 2026)
- Day 7: Sample logs: normal drive, missing message, burst traffic (done Jan 1, 2027)

## Week 2: Signals and diagnostics
- Day 8: Minimal DBC parser for BO_ and SG_ lines
- Day 9: Signal decoding: start bit, length, byte order, scale, offset
- Day 10: Decoded signal time series to CSV
- Day 11: UDS basics: detect diagnostic IDs 0x7DF and 0x7E8-0x7EF, decode service IDs
- Day 12: Negative response code decoder (0x7F responses)
- Day 13: DTC-style event summary from decoded signals and gaps
- Day 14: Config file for expected IDs and periods, pass/fail checks

## Week 3: Validation quality
- Day 15: Test report mode: expected vs actual, PASS/FAIL per check
- Day 16: CI with GitHub Actions running tests on push
- Day 17: README diagrams, architecture, example report screenshots data
- Day 18: Release v1.0.0, changelog, demo log walkthrough

## Rules
- One real feature or fix per day, tests first or with the feature.
- Every commit must change behavior, tests, or real documentation.
- No fake contribution commits.
