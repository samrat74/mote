"""Ogg Opus check: first page starts with OggS and holds an OpusHead packet."""
from pathlib import Path

def check_ogg_opus(path):
    """Return (ok, reason). Reads only the first 512 bytes."""
    try:
        with open(path, "rb") as f:
            head = f.read(512)
    except OSError as e:
        return False, f"cannot read: {e}"
    if len(head) < 47 or head[:4] != b"OggS":
        return False, "no OggS header"
    nseg = head[26]
    off = 27 + nseg
    if head[off:off + 8] != b"OpusHead":
        return False, "no OpusHead packet (not Opus)"
    # OpusHead: magic(8) version(1) channels(1) prestart(2) rate(4)
    if head[off + 8] >> 4 != 0:
        return False, "unsupported OpusHead version"
    if head[off + 9] == 0:
        return False, "zero channels"
    return True, "ok"

def is_opus_name(p):
    return Path(p).suffix.lower() == ".opus"
