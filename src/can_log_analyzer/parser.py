"""Parser for candump-style classic CAN and CAN FD log lines.

Classic CAN line:  (1700000000.000000) can0 123#DEADBEEF
CAN FD line:       (1700000000.000000) can0 123##1DEADBEEF00112233

In candump output a CAN FD frame uses ``##`` followed by one hex digit of
flags (bit 0 = BRS, bit 1 = ESI, bit 2 = FDF) and then the payload.
Classic CAN payloads are 0-8 bytes. CAN FD payloads are 0-64 bytes, but
only the discrete lengths defined for CAN FD are valid on the bus:
0-8, 12, 16, 20, 24, 32, 48 and 64 bytes.
"""

from dataclasses import dataclass
import re

# CAN FD payload lengths allowed on the bus, mapped to their DLC code.
# DLC codes 0-8 mean that many bytes; 9-15 map to the larger FD lengths.
FD_DLC_CODES = {12: 9, 16: 10, 20: 11, 24: 12, 32: 13, 48: 14, 64: 15}
FD_PAYLOAD_LENGTHS = frozenset(range(9)) | frozenset(FD_DLC_CODES)

# candump FD flag bits.
_FLAG_BRS = 0x1  # bit rate switch: data phase sent at the faster rate
_FLAG_ESI = 0x2  # error state indicator: sender is error passive
_FLAG_FDF = 0x4  # FD format indicator


@dataclass(frozen=True)
class CanFrame:
    timestamp: float
    channel: str
    can_id: int
    data: bytes
    extended: bool = False
    is_fd: bool = False
    brs: bool = False
    esi: bool = False

    @property
    def dlc(self):
        """Payload length in bytes."""
        return len(self.data)

    @property
    def dlc_code(self):
        """DLC code as transmitted: 0-8 for classic lengths, 9-15 for FD."""
        return FD_DLC_CODES.get(len(self.data), len(self.data))


_LINE = re.compile(
    r"^\((?P<ts>[0-9.]+)\)\s+(?P<ch>\S+)\s+"
    r"(?P<id>[0-9A-Fa-f]+)#(?P<fd>#(?P<flags>[0-9A-Fa-f]))?(?P<data>[0-9A-Fa-f]*)$"
)


def parse_line(line):
    m = _LINE.match(line.strip())
    if not m:
        raise ValueError(f"Invalid candump line: {line!r}")
    raw = m.group("data")
    if len(raw) % 2:
        raise ValueError("Data must contain whole bytes")
    data = bytes.fromhex(raw) if raw else b""
    can_id = int(m.group("id"), 16)
    extended = can_id > 0x7FF

    if m.group("fd") is None:
        if len(data) > 8:
            raise ValueError("Classic CAN data cannot exceed 8 bytes")
        return CanFrame(float(m.group("ts")), m.group("ch"), can_id, data, extended)

    flags = int(m.group("flags"), 16)
    if flags & ~(_FLAG_BRS | _FLAG_ESI | _FLAG_FDF):
        raise ValueError(f"Unknown CAN FD flags digit: {m.group('flags')!r}")
    if len(data) > 64:
        raise ValueError("CAN FD data cannot exceed 64 bytes")
    if len(data) not in FD_PAYLOAD_LENGTHS:
        raise ValueError(
            f"Invalid CAN FD payload length {len(data)} bytes; "
            "valid lengths are 0-8, 12, 16, 20, 24, 32, 48, 64"
        )
    return CanFrame(
        float(m.group("ts")),
        m.group("ch"),
        can_id,
        data,
        extended,
        is_fd=True,
        brs=bool(flags & _FLAG_BRS),
        esi=bool(flags & _FLAG_ESI),
    )


def parse_log(text):
    return [
        parse_line(line)
        for line in text.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
