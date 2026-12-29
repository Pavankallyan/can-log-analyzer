import argparse
import json
from pathlib import Path

from .analysis import DEFAULT_BITRATE, summarize
from .parser import parse_log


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
    args = p.parse_args(argv)
    frames = parse_log(Path(args.log).read_text())
    print(json.dumps(summarize(frames, bitrate=args.bitrate), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
