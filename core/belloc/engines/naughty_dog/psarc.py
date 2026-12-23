"""PSARC v1.4 (Sony PlayStation Archive), як у The Last of Us Part I.

Загаловак — 32 байты Big Endian: magic `PSAR`, версія, сціск (`oodl`), даўжыня TOC
(з загалоўкам і табліцай блокаў), памер запісу TOC (30), колькасць запісаў, памер
блока (64 КБ), сцягі. Запіс TOC: MD5 шляху (16), нумар першага блока ў табліцы
блокаў (u32), памер (u40), зрух у архіве (u40). Табліца блокаў — u16 на блок:
сціснуты памер; 0 — блок без сціску на ўвесь памер блока; памер, роўны памеру
распакаванага блока, — таксама без сціску. Запіс 0 — маніфест: шляхі праз NUL / \\n.

Блокі файла ляжаць запар ад яго зруху. Нумары блокаў у табліцы ў гульні — запар па
запісах, і за табліцай адразу пачынаюцца даныя: табліца расці не можа, таму новы
файл мусіць змясціцца ў блокі, якія займалі старыя (гл. layout).
"""
from __future__ import annotations

import hashlib
import struct
from typing import Callable, NamedTuple

HEADER = struct.Struct(">4sHH4sIIIII")

Read = Callable[[int, int], bytes]  # (зрух, колькасць) → байты архіва


class Entry(NamedTuple):
    i: int          # нумар запісу ў TOC
    md5: bytes
    blk: int
    usize: int
    offset: int


class Toc(NamedTuple):
    toc_len: int
    entry_size: int
    block_size: int
    entries: list[Entry]
    bst: list[int]

    def blocks(self, e: Entry) -> int:
        return -(-e.usize // self.block_size)

    def entry_pos(self, e: Entry) -> int:
        return HEADER.size + self.entry_size * e.i

    def bst_pos(self, blk: int) -> int:
        return HEADER.size + self.entry_size * len(self.entries) + 2 * blk


def read_toc(read: Read) -> Toc:
    magic, major, minor, _comp, toc_len, es, ec, bs, _flags = HEADER.unpack(read(0, HEADER.size))
    if magic != b"PSAR" or (major, minor) != (1, 4) or es != 30:
        raise SystemExit(f"не PSARC 1.4: {magic!r} {major}.{minor}, запіс {es}")
    raw = read(HEADER.size, toc_len - HEADER.size)
    entries = [Entry(i, raw[p:p + 16], int.from_bytes(raw[p + 16:p + 20], "big"),
                     int.from_bytes(raw[p + 20:p + 25], "big"), int.from_bytes(raw[p + 25:p + 30], "big"))
               for i, p in enumerate(range(0, es * ec, es))]
    n = (toc_len - HEADER.size - es * ec) // 2
    return Toc(toc_len, es, bs, entries, list(struct.unpack_from(f">{n}H", raw, es * ec)))


def path_md5(path: str) -> bytes:
    return hashlib.md5(path.encode()).digest()


def find(toc: Toc, path: str) -> Entry:
    h = path_md5(path)
    for e in toc.entries:
        if e.md5 == h:
            return e
    raise SystemExit(f"у архіве няма {path}")


def read_entry(read: Read, toc: Toc, e: Entry) -> bytes:
    out = bytearray()
    pos = e.offset
    for b in range(toc.blocks(e)):
        z, want = toc.bst[e.blk + b], min(toc.block_size, e.usize - len(out))
        n = z or toc.block_size
        chunk = read(pos, n if z else want)
        pos += n
        if not z or z == want:
            out += chunk[:want]
        else:
            import ooz  # pyooz: распакоўка Oodle (адкрытая рэалізацыя)
            out += ooz.decompress(chunk, want)
    if len(out) != e.usize:
        raise SystemExit(f"запіс {e.i}: распакавана {len(out)} байт, чакалася {e.usize}")
    return bytes(out)


def manifest(read: Read, toc: Toc) -> list[str]:
    data = read_entry(read, toc, toc.entries[0])
    return [p for p in data.replace(b"\n", b"\0").decode("utf-8").split("\0") if p]


def entry_bytes(e: Entry) -> bytes:
    return e.md5 + struct.pack(">I", e.blk) + e.usize.to_bytes(5, "big") + e.offset.to_bytes(5, "big")


def layout(toc: Toc, items: list[tuple[Entry, int, int]]) -> list[tuple[int, bytes]]:
    """Новыя даныя запісаў без сціску: items — [(запіс, новы памер, новы зрух)].
    Блокі ўсіх запісаў — адзін агульны пул (іх старыя нумары мусяць ісці запар): новыя
    запісы займаюць яго па чарзе. Вынік — латкі TOC [(зрух у архіве, байты)]."""
    old = sorted(items, key=lambda it: it[0].blk)
    start = old[0][0].blk
    end = start
    for e, _, _ in old:
        if e.blk != end:
            raise SystemExit(f"блокі запісаў {', '.join(str(e.i) for e, _, _ in old)} не запар")
        end += toc.blocks(e)
    patches, zs, blk = [], [], start
    for e, size, offset in items:
        n = -(-size // toc.block_size)
        new = e._replace(blk=blk, usize=size, offset=offset)
        patches.append((toc.entry_pos(e), entry_bytes(new)))
        zs += [0] * n
        blk += n
    if blk > end:
        over = sum(size for _, size, _ in items) - (end - start) * toc.block_size
        raise SystemExit(f"новы тэкст не змяшчаецца ў {end - start} блокаў па {toc.block_size}: "
                         f"лішніх {over} байт — скараціце пераклад")
    # 0 — блок без сціску, і апошні няпоўны таксама (так праверана ў гульні)
    zs += toc.bst[blk:end]
    patches.append((toc.bst_pos(start), struct.pack(f">{len(zs)}H", *zs)))
    return patches
