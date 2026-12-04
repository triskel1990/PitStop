"""Writes pitstop.ico: a checkered race flag (PNG inside ICO, no extra library)."""
import struct
import zlib

S, N, R = 256, 4, 40  # size, squares per side, corner radius


def px(x, y):
    cx, cy = min(max(x, R), S - 1 - R), min(max(y, R), S - 1 - R)
    if (x - cx) ** 2 + (y - cy) ** 2 > R * R:
        return b"\0\0\0\0"
    dark = ((x * N // S) + (y * N // S)) % 2
    return b"\x18\x1b\x22\xff" if dark else b"\xf2\xf4\xf8\xff"


def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))


raw = b"".join(b"\0" + b"".join(px(x, y) for x in range(S)) for y in range(S))
png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", S, S, 8, 6, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
ico = struct.pack("<HHH", 0, 1, 1) + struct.pack("<BBBBHHII", 0, 0, 0, 0, 1, 32, len(png), 22) + png
with open("pitstop.ico", "wb") as f:
    f.write(ico)
print("pitstop.ico", len(ico), "bytes")
