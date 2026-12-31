"""CSV and HTML report export for CAN log summaries and frames.

Two CSV exports, both plain CSV with a header row and ``\\n`` line endings
so they open cleanly in a spreadsheet and diff cleanly in git:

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

``summary_to_html`` renders the same summary as one standalone HTML page:
inline CSS, no JavaScript and no external assets, so the file can be
mailed or archived as-is. Rows for IDs with flagged timing gaps are
highlighted, and every gap is listed with how many times the typical
period it lasted. All text taken from the summary or the title is
HTML-escaped, and statistics that do not exist yet read ``n/a``.
"""

import csv
import html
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


_HTML_CSS = """
body { font-family: system-ui, sans-serif; margin: 2rem; color: #1a1a1a; }
table { border-collapse: collapse; margin: 1rem 0 2rem; }
th, td { border: 1px solid #bbb; padding: 0.3rem 0.6rem; text-align: right; }
th { background: #eee; }
td:first-child, th:first-child { text-align: left; }
tr.has-gap td { background: #fde8e8; }
td.gap-count { font-weight: bold; color: #8b0000; }
""".strip()

# (summary key, column label) for the per-ID table, in display order.
_ID_TABLE_COLUMNS = (
    ("count", "Count"),
    ("first_s", "First (s)"),
    ("last_s", "Last (s)"),
    ("period_mean_s", "Period mean (s)"),
    ("period_min_s", "Period min (s)"),
    ("period_max_s", "Period max (s)"),
    ("period_range_s", "Period range (s)"),
    ("jitter_s", "Jitter (s)"),
    ("gap_count", "Gaps"),
    ("estimated_bits", "Est. bits"),
    ("bus_load_percent", "Bus load (%)"),
)


def _fmt(value):
    """Render one HTML cell: missing statistics read n/a, text is escaped."""
    if value is None:
        return "n/a"
    return html.escape(str(value))


def _table(headers, rows):
    head = "".join(f"<th>{html.escape(h)}</th>" for h in headers)
    body = "\n".join(rows)
    return f"<table>\n<tr>{head}</tr>\n{body}\n</table>"


def summary_to_html(summary, title="CAN Log Report"):
    """A summarize() result as one standalone HTML page.

    The overview covers frame-type counts, duration and the bus-load
    estimate. The per-ID table is sorted by numeric CAN ID, like the CSV
    export, and rows whose ID has flagged timing gaps carry the
    ``has-gap`` class so they stand out. A separate section lists every
    gap with its length as a multiple of the typical period. Error-class
    and remote-ID sections appear only when the log contains them.
    """
    gaps = summary.get("gaps", [])
    gap_counts = {}
    for gap in gaps:
        gap_counts[gap["can_id"]] = gap_counts.get(gap["can_id"], 0) + 1

    overview = [
        ("Frames", summary.get("frames")),
        ("Data frames (classic / CAN FD)",
         f"{summary.get('data_frames')} "
         f"({summary.get('classic_frames')} / {summary.get('fd_frames')})"),
        ("Remote frames", summary.get("remote_frames")),
        ("Error frames", summary.get("error_frames")),
        ("Unique data IDs", summary.get("unique_ids")),
        ("Duration (s)", summary.get("duration_s")),
        ("Max payload (bytes)", summary.get("max_payload_bytes")),
        ("Assumed bitrate (bit/s)", summary.get("assumed_bitrate")),
        ("Estimated bus load (%)", summary.get("bus_load_percent")),
        ("Flagged timing gaps", len(gaps)),
    ]
    overview_rows = [
        f"<tr><td>{html.escape(label)}</td><td>{_fmt(value)}</td></tr>"
        for label, value in overview
    ]

    id_stats = summary.get("id_stats", {})
    id_rows = []
    for can_id in sorted(id_stats, key=lambda key: int(key, 16)):
        stats = {**id_stats[can_id], "gap_count": gap_counts.get(can_id, 0)}
        cells = [f"<td>{html.escape(can_id)}</td>"]
        for key, _label in _ID_TABLE_COLUMNS:
            css = ' class="gap-count"' if key == "gap_count" and stats[key] else ""
            cells.append(f"<td{css}>{_fmt(stats.get(key))}</td>")
        row_class = ' class="has-gap"' if stats["gap_count"] else ""
        id_rows.append(f"<tr{row_class}>{''.join(cells)}</tr>")
    if not id_rows:
        id_rows = [
            f'<tr><td colspan="{len(_ID_TABLE_COLUMNS) + 1}">'
            "No data frames in this log.</td></tr>"
        ]

    parts = [
        "<!DOCTYPE html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        f"<title>{html.escape(title)}</title>",
        f"<style>\n{_HTML_CSS}\n</style>",
        "</head>",
        "<body>",
        f"<h1>{html.escape(title)}</h1>",
        "<h2>Overview</h2>",
        _table(("Measure", "Value"), overview_rows),
        "<h2>Per-ID statistics</h2>",
        _table(
            ("CAN ID",) + tuple(label for _key, label in _ID_TABLE_COLUMNS),
            id_rows,
        ),
        "<h2>Timing gaps</h2>",
    ]
    if gaps:
        gap_rows = []
        for gap in gaps:
            multiple = (
                round(gap["gap_s"] / gap["typical_s"], 2)
                if gap.get("typical_s") else None
            )
            gap_rows.append(
                "<tr>"
                f"<td>{html.escape(str(gap['can_id']))}</td>"
                # after_index is 0-based within that ID's frames; a reader
                # counts occurrences from 1.
                f"<td>{gap['after_index'] + 1}</td>"
                f"<td>{_fmt(gap.get('gap_s'))}</td>"
                f"<td>{_fmt(gap.get('typical_s'))}</td>"
                f"<td>{_fmt(multiple)}</td>"
                "</tr>"
            )
        parts.append(_table(
            ("CAN ID", "After occurrence", "Gap (s)", "Typical period (s)",
             "Multiple of typical"),
            gap_rows,
        ))
    else:
        parts.append(
            "<p>No timing gaps flagged: no period exceeded 3x the "
            "typical period for its ID.</p>"
        )

    error_classes = summary.get("error_classes", {})
    if error_classes:
        parts += [
            "<h2>Error classes</h2>",
            _table(
                ("Error class", "Frames"),
                [
                    f"<tr><td>{html.escape(name)}</td><td>{count}</td></tr>"
                    for name, count in sorted(error_classes.items())
                ],
            ),
        ]
    remote_ids = summary.get("remote_ids", {})
    if remote_ids:
        parts += [
            "<h2>Remote frame requests</h2>",
            _table(
                ("CAN ID", "Requests"),
                [
                    f"<tr><td>{html.escape(can_id)}</td><td>{count}</td></tr>"
                    for can_id, count in sorted(
                        remote_ids.items(), key=lambda item: int(item[0], 16))
                ],
            ),
        ]
    parts += ["</body>", "</html>", ""]
    return "\n".join(parts)
