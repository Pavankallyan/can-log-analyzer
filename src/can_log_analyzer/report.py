"""CSV report export for CAN log summaries and individual frames.

Two exports, both plain CSV with a header row and ``\\n`` line endings so
they open cleanly in a spreadsheet and diff cleanly in git:

- ``summary_to_csv``: one row per data CAN ID, from the ``id_stats`` of a
  ``summarize()`` result, plus how many timing gaps were flagged for that
  ID. Values that do not exist yet (period statistics for an ID seen once,
  bus load for a zero-duration log) are empty cells, never the text
  ``None``, so spreadsheet formulas see blanks instead of strings.
- ``frames_to_csv``: one row per frame in log order, covering classic,
  CAN FD, remote and error frames. An error frame has no CAN ID (its ID
  field is an error-class mask), so its ``can_id`` cell is empty and the
  decoded classes appear in ``error_classes`` instead.

Multi-value cells (error classes, controller states) are joined with
``;`` so no cell needs CSV quoting. Booleans are written ``true`` /
``false`` and payloads as uppercase hex, matching candump notation.
"""

import csv
import io

ID_STATS_COLUMNS = (
    "can_id",
    "count",
    "first_s",
    "last_s",
    "period_mean_s",
    "period_min_s",
    "period_max_s",
    "period_range_s",
    "jitter_s",
    "gap_count",
    "estimated_bits",
    "bus_load_percent",
)

FRAME_COLUMNS = (
    "timestamp",
    "channel",
    "can_id",
    "frame_type",
    "extended",
    "is_fd",
    "brs",
    "esi",
    "is_remote",
    "requested_length",
    "dlc",
    "data_hex",
    "error_classes",
    "controller_states",
    "tx_error_counter",
    "rx_error_counter",
)


def _cell(value):
    """Render one CSV cell: None becomes empty, booleans true/false."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return value


def _write(columns, rows):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(columns)
    for row in rows:
        writer.writerow([_cell(row.get(column)) for column in columns])
    return out.getvalue()


def summary_to_csv(summary):
    """Per-ID statistics from a summarize() result, as CSV text.

    Rows are sorted by numeric CAN ID regardless of the order IDs appear
    in the summary, so exports of the same log are byte-identical.
    """
    gap_counts = {}
    for gap in summary.get("gaps", []):
        gap_counts[gap["can_id"]] = gap_counts.get(gap["can_id"], 0) + 1
    id_stats = summary.get("id_stats", {})
    rows = []
    for can_id in sorted(id_stats, key=lambda key: int(key, 16)):
        rows.append(
            {
                "can_id": can_id,
                "gap_count": gap_counts.get(can_id, 0),
                **id_stats[can_id],
            }
        )
    return _write(ID_STATS_COLUMNS, rows)


def frames_to_csv(frames):
    """Every frame in log order, as CSV text."""
    rows = []
    for frame in frames:
        rows.append(
            {
                "timestamp": f"{frame.timestamp:.6f}",
                "channel": frame.channel,
                # An error frame's ID field is a class mask, not an ID.
                "can_id": None if frame.is_error else hex(frame.can_id),
                "frame_type": frame.frame_type,
                "extended": frame.extended,
                "is_fd": frame.is_fd,
                "brs": frame.brs,
                "esi": frame.esi,
                "is_remote": frame.is_remote,
                "requested_length": (
                    frame.requested_length if frame.is_remote else None
                ),
                "dlc": frame.dlc,
                "data_hex": frame.data.hex().upper(),
                "error_classes": ";".join(frame.error_classes),
                "controller_states": ";".join(frame.controller_states),
                "tx_error_counter": frame.tx_error_counter,
                "rx_error_counter": frame.rx_error_counter,
            }
        )
    return _write(FRAME_COLUMNS, rows)
