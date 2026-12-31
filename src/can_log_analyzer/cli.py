import argparse
import json
from pathlib import Path

from .analysis import DEFAULT_BITRATE, summarize
from .parser import parse_log
from .report import frames_to_csv, summary_to_csv, summary_to_html


def main(argv=None):
    p = argparse.ArgumentParser(description="Analyze candump-style CAN logs")
    p.add_argument("log", help="Path to candump log")
    p.add_argument(
        "--bitrate",
        type=int,
        default=DEFAULT_BITRATE,
        help="Nominal bus bitrate in bit/s for the bus-load estimate "
        f"(default {DEFAULT_BITRATE})",
    )
    p.add_argument(
        "--format",
        choices=("json", "csv", "frames-csv", "html"),
        default="json",
        help="Output format: json summary (default), csv per-ID report, "
        "frames-csv with one row per frame, or a standalone html report",
    )
    args = p.parse_args(argv)
    frames = parse_log(Path(args.log).read_text())
    if args.format == "frames-csv":
        print(frames_to_csv(frames), end="")
    elif args.format == "html":
        summary = summarize(frames, bitrate=args.bitrate)
        title = f"CAN Log Report: {Path(args.log).name}"
        print(summary_to_html(summary, title=title), end="")
    elif args.format == "csv":
        summary = summarize(frames, bitrate=args.bitrate)
        print(summary_to_csv(summary), end="")
    else:
        print(json.dumps(summarize(frames, bitrate=args.bitrate), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
