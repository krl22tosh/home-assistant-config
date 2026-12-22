"""Minimal CBOR encode/decode for the Glowrium A2 BLE protocol (no dependencies)."""
from __future__ import annotations

import struct
from typing import Any


def encode_uint(n: int) -> bytes:
    if n < 0:
        raise ValueError("negative values not supported")
    if n < 24:
        return bytes([n])
    if n < 256:
        return bytes([0x18, n])
    if n < 65536:
        return b"\x19" + n.to_bytes(2, "big")
    return b"\x1a" + n.to_bytes(4, "big")


def encode_set(key: int, value: int) -> bytes:
    """CBOR map with one entry: {key: value}."""
    return b"\xa1" + encode_uint(key) + encode_uint(value)


def _read(data: bytes, i: int) -> tuple[Any, int]:
    b = data[i]
    i += 1
    major, info = b >> 5, b & 0x1F

    if major == 7:
        if info == 20:
            return False, i
        if info == 21:
            return True, i
        if info in (22, 23):
            return None, i
        if info == 25:
            return struct.unpack(">e", data[i : i + 2])[0], i + 2
        if info == 26:
            return struct.unpack(">f", data[i : i + 4])[0], i + 4
        if info == 27:
            return struct.unpack(">d", data[i : i + 8])[0], i + 8
        raise ValueError("unsupported simple value")

    if info < 24:
        arg = info
    elif info == 24:
        arg = data[i]
        i += 1
    elif info == 25:
        arg = int.from_bytes(data[i : i + 2], "big")
        i += 2
    elif info == 26:
        arg = int.from_bytes(data[i : i + 4], "big")
        i += 4
    elif info == 27:
        arg = int.from_bytes(data[i : i + 8], "big")
        i += 8
    else:
        raise ValueError("indefinite length not supported")

    if major == 0:
        return arg, i
    if major == 1:
        return -1 - arg, i
    if major in (2, 3):
        if i + arg > len(data):
            raise ValueError("truncated")
        chunk = bytes(data[i : i + arg])
        return (chunk if major == 2 else chunk.decode("utf-8", "replace")), i + arg
    if major == 4:
        out = []
        for _ in range(arg):
            item, i = _read(data, i)
            out.append(item)
        return out, i
    if major == 5:
        result = {}
        for _ in range(arg):
            k, i = _read(data, i)
            v, i = _read(data, i)
            result[k] = v
        return result, i
    if major == 6:  # tag: ignore and read the tagged item
        return _read(data, i)
    raise ValueError("bad major type")


def decode(data: bytes) -> Any:
    """Decode the first CBOR item in data. Raises ValueError on bad input."""
    try:
        value, _ = _read(bytes(data), 0)
    except (IndexError, struct.error) as err:
        raise ValueError("truncated") from err
    return value
