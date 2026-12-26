import sys
sys.path.insert(0,"src")
from can_log_analyzer import parse_line,parse_log,summarize
def test_parse_standard_frame():
    f=parse_line("(1700000000.100000) can0 123#DEADBEEF")
    assert f.can_id==0x123 and f.data.hex()=="deadbeef" and not f.extended
def test_parse_extended_frame():
    f=parse_line("(1.0) can1 18FF50E5#0102")
    assert f.extended and f.dlc==2
def test_summary_detects_gap():
    text="\n".join([f"({t:.1f}) can0 123#00" for t in [0,.1,.2,1.0,1.1]])
    s=summarize(parse_log(text)); assert s["frames"]==5 and len(s["gaps"])==1
def test_invalid_line():
    try: parse_line("bad")
    except ValueError: pass
    else: raise AssertionError
