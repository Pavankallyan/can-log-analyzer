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

def test_parse_remote_frame_with_requested_length():
    f = parse_line("(1.0) can0 123#R8")
    assert f.is_remote and f.frame_type == "remote"
    assert f.can_id == 0x123 and f.data == b""
    assert f.requested_length == 8 and f.dlc == 8 and f.dlc_code == 8

def test_parse_remote_frame_without_length():
    f = parse_line("(1.0) can0 123#R")
    assert f.is_remote and f.requested_length == 0 and f.dlc == 0

def test_parse_remote_extended_frame():
    f = parse_line("(1.0) can1 18FF50E5#R4")
    assert f.is_remote and f.extended and f.requested_length == 4

def test_remote_frame_invalid_forms_rejected():
    # Requested length is 0-8, a remote frame has no payload, and
    # CAN FD has no remote frames.
    for line in ("(1.0) can0 123#R9", "(1.0) can0 123#R8FF",
                 "(1.0) can0 123##1R8"):
        try:
            parse_line(line)
        except ValueError:
            pass
        else:
            raise AssertionError(f"{line} should be rejected")

def test_parse_error_frame_bus_off():
    # CAN_ERR_FLAG | CAN_ERR_BUSOFF, TX error counter 0xFF in data[6].
    f = parse_line("(1.0) can0 20000040#000000000000FF00")
    assert f.is_error and f.frame_type == "error" and not f.extended
    assert f.error_mask == 0x40 and f.error_classes == ("bus_off",)
    assert f.tx_error_counter == 0xFF and f.rx_error_counter == 0

def test_parse_error_frame_controller_warning():
    # Controller class, data[1] = RX warning, counters in data[6]/data[7].
    f = parse_line("(1.0) can0 20000004#0004000000002060")
    assert f.error_classes == ("controller",)
    assert f.controller_states == ("rx_warning",)
    assert f.tx_error_counter == 0x20 and f.rx_error_counter == 0x60

def test_parse_error_frame_multiple_classes():
    # No-ACK and bus-error reported in one frame: mask 0x20 | 0x80.
    f = parse_line("(1.0) can0 200000A0#0000000000000000")
    assert f.error_classes == ("no_ack", "bus_error")

def test_error_frame_invalid_forms_rejected():
    # Error frames carry exactly 8 detail bytes and are never remote or FD.
    for line in ("(1.0) can0 20000004#0004", "(1.0) can0 20000004#R8",
                 "(1.0) can0 20000004##1" + "00" * 8):
        try:
            parse_line(line)
        except ValueError:
            pass
        else:
            raise AssertionError(f"{line} should be rejected")

def test_summary_counts_remote_and_error_separately():
    text = "\n".join([
        "(0.0) can0 123#11223344",
        "(0.1) can0 456#R8",
        "(0.2) can0 20000040#000000000000FF00",
        "(0.3) can0 20000100#0000000000000000",
    ])
    s = summarize(parse_log(text))
    assert s["frames"] == 4 and s["data_frames"] == 1
    assert s["classic_frames"] == 1 and s["fd_frames"] == 0
    assert s["remote_frames"] == 1 and s["error_frames"] == 2
    assert s["error_classes"] == {"bus_off": 1, "restarted": 1}
    # The error mask is not a CAN ID and its 8 detail bytes are not payload.
    assert s["ids"] == {"0x123": 1} and s["unique_ids"] == 1
    assert s["remote_ids"] == {"0x456": 1}
    assert s["max_payload_bytes"] == 4

def test_remote_requests_do_not_hide_a_data_gap():
    # Data for 0x123 stops after 0.2 while remote requests keep coming;
    # the gap must still be reported from the data frames alone.
    lines = [f"({t:.1f}) can0 123#00" for t in (0, .1, .2, 1.0, 1.1)]
    lines += [f"({t:.1f}) can0 123#R1" for t in (.3, .4, .5, .6, .7, .8, .9)]
    s = summarize(parse_log("\n".join(lines)))
    assert len(s["gaps"]) == 1 and s["remote_frames"] == 7

def test_per_id_period_stats_and_jitter():
    # 0x123 every 100 ms with one 120 ms period; 0x456 seen once.
    lines = [f"({t:.3f}) can0 123#11223344" for t in (0, .1, .2, .32)]
    lines.append("(0.05) can0 456#AABB")
    s = summarize(parse_log("\n".join(lines)))
    st = s["id_stats"]["0x123"]
    assert st["count"] == 4 and st["first_s"] == 0 and st["last_s"] == 0.32
    assert st["period_mean_s"] == 0.106667
    assert st["period_min_s"] == 0.1 and st["period_max_s"] == 0.12
    assert st["period_range_s"] == 0.02
    # Population stdev of [0.1, 0.1, 0.12].
    assert abs(st["jitter_s"] - 0.009428) < 1e-6
    single = s["id_stats"]["0x456"]
    assert single["count"] == 1
    assert single["period_mean_s"] is None and single["jitter_s"] is None

def test_gap_flagged_with_only_two_periods():
    # Regression: deltas [0.1, 0.9]; the old upper-median typical period
    # was the 0.9 s gap itself, so the gap was never flagged.
    text = "\n".join(f"({t:.1f}) can0 123#00" for t in (0, .1, 1.0))
    s = summarize(parse_log(text))
    assert len(s["gaps"]) == 1
    assert s["gaps"][0]["gap_s"] == 0.9 and s["gaps"][0]["typical_s"] == 0.1

def test_frame_bits_model():
    from can_log_analyzer import frame_bits
    assert frame_bits(parse_line("(0.0) can0 123#11223344")) == 47 + 32
    assert frame_bits(parse_line("(0.0) can0 18FF50E5#0102")) == 67 + 16
    # Remote frames occupy the bus but carry no data field.
    assert frame_bits(parse_line("(0.0) can0 123#R8")) == 47
    # FD: 54-bit overhead up to 16 bytes, 58 above (longer CRC).
    assert frame_bits(parse_line("(0.0) can0 123##1" + "AB" * 12)) == 54 + 96
    assert frame_bits(parse_line("(0.0) can0 123##1" + "AB" * 32)) == 58 + 256
    # SocketCAN error frames are not transmitted.
    assert frame_bits(parse_line("(0.0) can0 20000040#000000000000FF00")) == 0

def test_bus_load_estimate():
    # 11 frames of 4 data bytes, one every 100 ms over 1 s at 500 kbit/s:
    # 11 * 79 bits / (1 s * 500000) = 0.1738 %.
    text = "\n".join(f"({t / 10:.1f}) can0 123#11223344" for t in range(11))
    s = summarize(parse_log(text))
    assert s["assumed_bitrate"] == 500000
    assert s["estimated_bus_bits"] == 11 * 79
    assert s["bus_load_percent"] == 0.1738
    assert s["id_stats"]["0x123"]["bus_load_percent"] == 0.1738
    # Halving the assumed bitrate doubles the load.
    s2 = summarize(parse_log(text), bitrate=250000)
    assert s2["bus_load_percent"] == 0.3476

def test_bus_load_counts_remote_but_not_error_frames():
    text = "\n".join([
        "(0.0) can0 123#11223344",
        "(0.5) can0 456#R8",
        "(1.0) can0 20000040#000000000000FF00",
    ])
    s = summarize(parse_log(text))
    assert s["estimated_bus_bits"] == 79 + 47
    # Per-ID load covers data frames only; remote load is in the total.
    assert s["id_stats"]["0x123"]["estimated_bits"] == 79

def test_bus_load_undefined_for_zero_duration():
    s = summarize(parse_log("(1.0) can0 123#00"))
    assert s["bus_load_percent"] is None
    assert s["id_stats"]["0x123"]["bus_load_percent"] is None

def test_invalid_bitrate_rejected():
    try:
        summarize(parse_log("(1.0) can0 123#00"), bitrate=0)
    except ValueError:
        pass
    else:
        raise AssertionError

def test_summary_csv_per_id_rows():
    import csv, io
    from can_log_analyzer import summary_to_csv
    lines = [f"({t:.3f}) can0 123#11223344" for t in (0, .1, .2, 1.0)]
    lines.append("(0.05) can0 456#AABB")
    text = summary_to_csv(summarize(parse_log("\n".join(lines))))
    assert "\r" not in text and text.endswith("\n")
    rows = list(csv.DictReader(io.StringIO(text)))
    assert [r["can_id"] for r in rows] == ["0x123", "0x456"]
    r = rows[0]
    assert r["count"] == "4" and r["first_s"] == "0.0" and r["last_s"] == "1.0"
    assert r["period_mean_s"] == "0.333333"
    assert r["period_min_s"] == "0.1" and r["period_max_s"] == "0.8"
    assert r["period_range_s"] == "0.7"
    # Ideal jitter is 0.33; float timestamps shift it in the 5th decimal.
    assert abs(float(r["jitter_s"]) - 0.33) < 1e-4
    # The 0.8 s period after a 0.1 s typical period is one flagged gap.
    assert r["gap_count"] == "1"
    assert r["estimated_bits"] == "316" and r["bus_load_percent"] == "0.0632"
    # An ID seen once has no period statistics: empty cells, not "None".
    single = rows[1]
    assert single["count"] == "1" and single["gap_count"] == "0"
    for column in ("period_mean_s", "period_min_s", "period_max_s",
                   "period_range_s", "jitter_s"):
        assert single[column] == ""
    assert "None" not in text

def test_summary_csv_sorted_by_numeric_id_and_empty_log():
    from can_log_analyzer import summary_to_csv
    # Lexically "0x1000" < "0x456"; numerically 0x456 comes first.
    summary = {"id_stats": {"0x1000": {"count": 1}, "0x456": {"count": 2}},
               "gaps": []}
    lines = summary_to_csv(summary).splitlines()
    assert lines[0].startswith("can_id,count,first_s,last_s,")
    assert [line.split(",")[0] for line in lines[1:]] == ["0x456", "0x1000"]
    # An empty log exports just the header row.
    assert summary_to_csv(summarize([])).splitlines() == [lines[0]]

def test_frames_csv_all_frame_types():
    import csv, io
    from can_log_analyzer import frames_to_csv
    text = "\n".join([
        "(0.0) can0 123#11223344",
        "(0.1) can0 123##1" + "AB" * 12,
        "(0.2) can1 18FF50E5#R4",
        "(0.3) can0 20000004#0004000000002060",
        "(0.4) can0 200000A0#0000000000000000",
    ])
    out = frames_to_csv(parse_log(text))
    assert "\r" not in out and out.endswith("\n")
    rows = list(csv.DictReader(io.StringIO(out)))
    assert [r["frame_type"] for r in rows] == [
        "classic", "fd", "remote", "error", "error"]
    classic, fd, remote, error, multi = rows
    assert classic["timestamp"] == "0.000000" and classic["channel"] == "can0"
    assert classic["can_id"] == "0x123" and classic["extended"] == "false"
    assert classic["dlc"] == "4" and classic["data_hex"] == "11223344"
    assert classic["requested_length"] == "" and classic["error_classes"] == ""
    assert fd["is_fd"] == "true" and fd["brs"] == "true" and fd["esi"] == "false"
    assert fd["dlc"] == "12" and fd["data_hex"] == "AB" * 12
    assert remote["can_id"] == "0x18ff50e5" and remote["extended"] == "true"
    assert remote["is_remote"] == "true" and remote["requested_length"] == "4"
    assert remote["dlc"] == "4" and remote["data_hex"] == ""
    # An error frame has no CAN ID; its mask decodes to classes instead.
    assert error["can_id"] == "" and error["error_classes"] == "controller"
    assert error["controller_states"] == "rx_warning"
    assert error["tx_error_counter"] == "32" and error["rx_error_counter"] == "96"
    assert error["dlc"] == "8" and error["data_hex"] == "0004000000002060"
    # Several classes in one frame join with ";" inside a single cell.
    assert multi["error_classes"] == "no_ack;bus_error"

def test_frames_csv_empty_log_is_header_only():
    from can_log_analyzer import frames_to_csv
    lines = frames_to_csv([]).splitlines()
    assert len(lines) == 1 and lines[0].startswith("timestamp,channel,can_id,")

def test_cli_csv_formats_and_json_default():
    import contextlib, io, json, tempfile, os
    from can_log_analyzer.cli import main
    log = "(0.0) can0 123#11223344\n(0.1) can0 123#11223345\n"
    with tempfile.NamedTemporaryFile(
            "w", suffix=".log", delete=False) as f:
        f.write(log)
        path = f.name
    try:
        for fmt, header in (("csv", "can_id,count,"),
                            ("frames-csv", "timestamp,channel,")):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                assert main([path, "--format", fmt]) == 0
            assert out.getvalue().splitlines()[0].startswith(header)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            assert main([path]) == 0
        assert json.loads(out.getvalue())["frames"] == 2
    finally:
        os.unlink(path)

def test_html_report_id_table_and_gap_highlight():
    from can_log_analyzer import summary_to_html
    lines = [f"({t:.3f}) can0 123#11223344" for t in (0, .1, .2, 1.0)]
    lines.append("(0.05) can0 456#AABB")
    page = summary_to_html(summarize(parse_log("\n".join(lines))))
    assert page.startswith("<!DOCTYPE html>") and page.endswith("</html>\n")
    # Standalone: inline CSS only, no scripts or external assets.
    assert "<style>" in page and "<script" not in page
    assert "http://" not in page and "https://" not in page
    # Both IDs are in the table, sorted by numeric ID.
    assert page.index("<td>0x123</td>") < page.index("<td>0x456</td>")
    # The 0x123 row is highlighted for its one flagged gap (0.8 s after a
    # 0.1 s typical period, following the 3rd occurrence); 0x456 is not.
    assert '<tr class="has-gap"><td>0x123</td>' in page
    assert page.count('class="has-gap"') == 1
    assert '<td class="gap-count">1</td>' in page
    assert "<td>0x123</td><td>3</td><td>0.8</td><td>0.1</td><td>8.0</td>" in page
    assert "Flagged timing gaps</td><td>1</td>" in page

def test_html_report_escapes_title_and_text():
    from can_log_analyzer import summary_to_html
    page = summary_to_html(
        summarize(parse_log("(0.0) can0 123#00")),
        title='<script>alert("x")</script> & drive.log',
    )
    assert "<script>" not in page
    assert "&lt;script&gt;" in page and "&amp; drive.log" in page

def test_html_report_empty_and_single_frame_logs():
    from can_log_analyzer import summary_to_html
    empty = summary_to_html(summarize([]))
    assert "No data frames in this log." in empty
    assert "No timing gaps flagged" in empty
    # A single frame has no period statistics and no bus load: n/a cells,
    # never the text None.
    single = summary_to_html(summarize(parse_log("(1.0) can0 123#00")))
    assert "n/a" in single and "None" not in single
    assert 'class="has-gap"' not in single

def test_html_report_error_and_remote_sections():
    from can_log_analyzer import summary_to_html
    text = "\n".join([
        "(0.0) can0 123#11223344",
        "(0.1) can0 456#R8",
        "(0.2) can0 20000040#000000000000FF00",
        "(0.3) can0 200000A0#0000000000000000",
    ])
    page = summary_to_html(summarize(parse_log(text)))
    assert "<h2>Error classes</h2>" in page
    assert "<td>bus_off</td><td>1</td>" in page
    assert "<td>no_ack</td><td>1</td>" in page
    assert "<h2>Remote frame requests</h2>" in page
    assert "<td>0x456</td><td>1</td>" in page
    # A plain data log gets neither section.
    plain = summary_to_html(summarize(parse_log("(0.0) can0 123#00")))
    assert "Error classes" not in plain
    assert "Remote frame requests" not in plain

def test_cli_html_format():
    import contextlib, io, tempfile, os
    from can_log_analyzer.cli import main
    log = "(0.0) can0 123#11223344\n(0.1) can0 123#11223345\n"
    with tempfile.NamedTemporaryFile(
            "w", suffix=".log", delete=False) as f:
        f.write(log)
        path = f.name
    try:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            assert main([path, "--format", "html"]) == 0
        page = out.getvalue()
        assert page.startswith("<!DOCTYPE html>")
        # The report title carries the log file name.
        assert f"CAN Log Report: {os.path.basename(path)}" in page
        assert "<td>0x123</td>" in page
    finally:
        os.unlink(path)

def _sample_summary(name):
    from pathlib import Path
    path = Path(__file__).resolve().parents[1] / "examples" / name
    return summarize(parse_log(path.read_text()))

def test_sample_logs_match_generator():
    # The committed logs are generated, not hand-edited: regenerating
    # must reproduce them byte for byte, and timestamps must not go
    # backwards within a log.
    import importlib.util
    from pathlib import Path
    examples = Path(__file__).resolve().parents[1] / "examples"
    spec = importlib.util.spec_from_file_location(
        "generate_sample_logs", examples / "generate_sample_logs.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for name, build in module.SAMPLE_LOGS.items():
        text = (examples / name).read_text()
        assert text == build()
        frames = parse_log(text)
        stamps = [f.timestamp for f in frames]
        assert stamps == sorted(stamps)
        assert all(f.frame_type == "classic" for f in frames)

def test_normal_drive_sample_log():
    s = _sample_summary("normal-drive.log")
    assert s["frames"] == 37 and s["duration_s"] == 2.0
    assert s["ids"] == {"0x100": 21, "0x200": 11, "0x300": 5}
    assert s["gaps"] == []
    # Each ID is exactly periodic: 100 / 200 / 500 ms, zero jitter.
    for can_id, period in (("0x100", 0.1), ("0x200", 0.2), ("0x300", 0.5)):
        st = s["id_stats"][can_id]
        assert st["period_mean_s"] == period
        assert st["period_min_s"] == st["period_max_s"] == period
        assert st["jitter_s"] == 0.0
    assert s["bus_load_percent"] == 0.3515

def test_missing_message_sample_log():
    s = _sample_summary("missing-message.log")
    assert s["frames"] == 28 and s["duration_s"] == 2.0
    # 0x100 drops 9 of its 21 frames; the other IDs are unaffected.
    assert s["ids"] == {"0x100": 12, "0x200": 11, "0x300": 5}
    # One flagged gap: 1.0 s where 0.1 s is typical, after the 6th
    # occurrence of 0x100 (the frame at 0.5 s).
    assert s["gaps"] == [{"can_id": "0x100", "after_index": 5,
                          "gap_s": 1.0, "typical_s": 0.1}]
    assert s["id_stats"]["0x100"]["period_max_s"] == 1.0
    assert s["id_stats"]["0x200"]["jitter_s"] == 0.0

def test_burst_traffic_sample_log():
    s = _sample_summary("burst-traffic.log")
    assert s["frames"] == 211 and s["duration_s"] == 0.5
    assert s["ids"] == {"0x100": 6, "0x200": 3, "0x300": 2, "0x400": 200}
    burst = s["id_stats"]["0x400"]
    assert burst["period_mean_s"] == 0.001 and burst["jitter_s"] == 0.0
    # A regular burst is not a timing gap, but it dominates bus load:
    # 9.2916 % overall against 0.3515 % for the normal-drive log.
    assert s["gaps"] == []
    assert s["bus_load_percent"] == 9.2916
    assert burst["bus_load_percent"] == 8.88
    normal = _sample_summary("normal-drive.log")
    assert s["bus_load_percent"] > 10 * normal["bus_load_percent"]
