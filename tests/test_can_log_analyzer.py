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

def test_parse_can_fd_frame_with_brs():
    # 12-byte FD payload; flags digit 1 = BRS set, ESI clear.
    f = parse_line("(1.0) can0 123##1" + "AB" * 12)
    assert f.is_fd and f.brs and not f.esi
    assert f.dlc == 12 and f.dlc_code == 9
    assert f.data == bytes.fromhex("AB" * 12)

def test_parse_can_fd_max_payload():
    f = parse_line("(1.0) can0 456##0" + "00" * 64)
    assert f.is_fd and not f.brs and f.dlc == 64 and f.dlc_code == 15

def test_parse_can_fd_extended_id_and_esi():
    # flags digit 3 = BRS + ESI on a 29-bit extended ID.
    f = parse_line("(1.0) can1 18FF50E5##3" + "11" * 16)
    assert f.is_fd and f.extended and f.brs and f.esi and f.dlc_code == 10

def test_can_fd_invalid_payload_length():
    # 9 and 10 bytes are not valid CAN FD lengths on the bus.
    for n in (9, 10, 40):
        try:
            parse_line("(1.0) can0 123##1" + "00" * n)
        except ValueError:
            pass
        else:
            raise AssertionError(f"{n}-byte FD payload should be rejected")

def test_can_fd_payload_over_64_bytes():
    try:
        parse_line("(1.0) can0 123##1" + "00" * 65)
    except ValueError:
        pass
    else:
        raise AssertionError

def test_classic_frame_over_8_bytes_still_rejected():
    try:
        parse_line("(1.0) can0 123#" + "00" * 9)
    except ValueError:
        pass
    else:
        raise AssertionError

def test_summary_counts_classic_and_fd():
    text = "\n".join([
        "(0.0) can0 123#11223344",
        "(0.1) can0 123##1" + "AB" * 32,
        "(0.2) can0 456#AABB",
    ])
    s = summarize(parse_log(text))
    assert s["frames"] == 3
    assert s["classic_frames"] == 2 and s["fd_frames"] == 1
    assert s["max_payload_bytes"] == 32
