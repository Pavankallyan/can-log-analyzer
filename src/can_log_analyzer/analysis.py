from collections import Counter, defaultdict


def summarize(frames):
    frames = list(frames)
    # Remote frames request a data frame and error frames are SocketCAN
    # diagnostics; neither is application data arriving on the bus, so ID
    # counts, payload size and gap detection use data frames only. A stream
    # of remote requests must not hide that the data frame stopped arriving.
    data_frames = [f for f in frames if not f.is_remote and not f.is_error]
    remote_frames = [f for f in frames if f.is_remote]
    error_frames = [f for f in frames if f.is_error]

    counts = Counter(f.can_id for f in data_frames)
    times = defaultdict(list)
    for f in data_frames:
        times[f.can_id].append(f.timestamp)
    gaps = []
    for can_id, ts in times.items():
        ts = sorted(ts)
        deltas = [b - a for a, b in zip(ts, ts[1:])]
        if len(deltas) >= 2:
            typical = sorted(deltas)[len(deltas) // 2]
            for i, d in enumerate(deltas):
                if typical > 0 and d > typical * 3:
                    gaps.append(
                        {
                            "can_id": hex(can_id),
                            "after_index": i,
                            "gap_s": round(d, 6),
                            "typical_s": round(typical, 6),
                        }
                    )

    fd_frames = sum(1 for f in data_frames if f.is_fd)
    error_classes = Counter()
    for f in error_frames:
        # One error frame can report several classes; count each class.
        error_classes.update(f.error_classes)
    return {
        "frames": len(frames),
        "data_frames": len(data_frames),
        "classic_frames": len(data_frames) - fd_frames,
        "fd_frames": fd_frames,
        "remote_frames": len(remote_frames),
        "error_frames": len(error_frames),
        "error_classes": dict(sorted(error_classes.items())),
        "max_payload_bytes": max((f.dlc for f in data_frames), default=0),
        "unique_ids": len(counts),
        "duration_s": round(
            max(f.timestamp for f in frames) - min(f.timestamp for f in frames), 6
        ) if frames else 0.0,
        "ids": {hex(k): v for k, v in sorted(counts.items())},
        "remote_ids": {
            hex(k): v
            for k, v in sorted(Counter(f.can_id for f in remote_frames).items())
        },
        "gaps": gaps,
    }
