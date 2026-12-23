"""Text2 — табліца радкоў мовы (text2/<мова>.<табліца> у core.psarc), Little Endian:

  u32 count
  count × (u64 id, u64 зрух)   — індэкс (па id)
  радкі UTF-8 з NUL            — зрух адносна пачатку радкоў

Зрух 0 — радок-заглушка гульні (у TLOU на яго не паказвае ні адзін id, але без яго
гульня, падобна, чытае тэкст са зрухам). Некалькі id могуць паказваць на адзін радок.
"""
from __future__ import annotations

import struct


def index(data: bytes) -> tuple[list[tuple[int, int]], int]:
    n, = struct.unpack_from("<I", data)
    return [struct.unpack_from("<QQ", data, 4 + 16 * i) for i in range(n)], 4 + 16 * n


def _text(data: bytes, base: int, off: int) -> str:
    p = base + off
    return data[p:data.index(b"\0", p)].decode("utf-8")


def parse(data: bytes) -> dict[int, str]:
    """{id: тэкст} у парадку радкоў у блоку (у TLOU — парадак сцэн; індэкс — па id);
    без id, якія паказваюць на зрух 0 (тэксту няма)."""
    idx, base = index(data)
    return {i: _text(data, base, off) for i, off in sorted(idx, key=lambda x: x[1]) if off}


def build(data: bytes, new: dict[int, str]) -> bytes:
    """Табліца з тэкстам new па id. Індэкс і парадак радкоў — як у арыгінале; id, што
    дзялілі радок, дзеляць яго і далей, калі тэкст у іх аднолькавы; новыя зрухі —
    запар, без лішніх байтаў (кавалкі паміж радкамі ў арыгінале выкідваюцца)."""
    idx, base = index(data)
    by_off: dict[int, list[int]] = {}
    for i, off in idx:
        by_off.setdefault(off, []).append(i)
    # заглушка на зруху 0 — да першага радка; на яго не паказвае ні адзін id,
    # але ён мусіць застацца
    first = min((off for off in by_off if off), default=len(data) - base)
    block, where = bytearray(data[base:base + first]), {}
    for off in sorted(by_off):
        slots: dict[str, int] = {}
        if not off:
            where.update(dict.fromkeys(by_off[off], 0))
            continue
        for i in by_off[off]:
            t = new.get(i)
            t = _text(data, base, off) if t is None else t
            if t not in slots:
                slots[t] = len(block)
                block += t.encode("utf-8") + b"\0"
            where[i] = slots[t]
    return struct.pack("<I", len(idx)) + b"".join(struct.pack("<QQ", i, where[i]) for i, _ in idx) + bytes(block)
