from dataclasses import dataclass
import re
@dataclass(frozen=True)
class CanFrame:
    timestamp: float
    channel: str
    can_id: int
    data: bytes
    extended: bool = False
    @property
    def dlc(self): return len(self.data)
_LINE=re.compile(r"^\((?P<ts>[0-9.]+)\)\s+(?P<ch>\S+)\s+(?P<id>[0-9A-Fa-f]+)#(?P<data>[0-9A-Fa-f]*)$")
def parse_line(line):
    m=_LINE.match(line.strip())
    if not m: raise ValueError(f"Invalid candump line: {line!r}")
    raw=m.group("data")
    if len(raw)%2: raise ValueError("Data must contain whole bytes")
    data=bytes.fromhex(raw) if raw else b""
    if len(data)>8: raise ValueError("Classic CAN data cannot exceed 8 bytes")
    can_id=int(m.group("id"),16)
    return CanFrame(float(m.group("ts")),m.group("ch"),can_id,data,can_id>0x7FF)
def parse_log(text):
    return [parse_line(line) for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")]
