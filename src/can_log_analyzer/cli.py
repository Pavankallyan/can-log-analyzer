import argparse,json,sys
from pathlib import Path
from .parser import parse_log
from .analysis import summarize
def main(argv=None):
    p=argparse.ArgumentParser(description="Analyze candump-style CAN logs")
    p.add_argument("log",help="Path to candump log")
    args=p.parse_args(argv)
    frames=parse_log(Path(args.log).read_text())
    print(json.dumps(summarize(frames),indent=2))
    return 0
if __name__=="__main__": raise SystemExit(main())
