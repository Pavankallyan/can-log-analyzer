from collections import Counter, defaultdict


def summarize(frames):
    frames = list(frames)
    if not frames:
        return {
            "frames": 0,
            "classic_frames": 0,
            "fd_frames": 0,
            "max_payload_bytes": 0,
            "unique_ids": 0,
            "duration_s": 0.0,
            "ids": {},
            "gaps": [],
        }
    counts = Counter(f.can_id for f in frames)
    times = defaultdict(list)
    for f in frames:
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
    fd_frames = sum(1 for f in frames if f.is_fd)
    return {
        "frames": len(frames),
        "classic_frames": len(frames) - fd_frames,
        "fd_frames": fd_frames,
        "max_payload_bytes": max(f.dlc for f in frames),
        "unique_ids": len(counts),
        "duration_s": round(
            max(f.timestamp for f in frames) - min(f.timestamp for f in frames), 6
        ),
        "ids": {hex(k): v for k, v in sorted(counts.items())},
        "gaps": gaps,
    }
