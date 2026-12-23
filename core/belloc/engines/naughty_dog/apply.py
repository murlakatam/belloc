"""payload, apply, restore, installed: наш пераклад → табліцы мовы target у core.psarc.

Табліцы text2/<target>.* збіраюцца нанова з нашым тэкстам (text2.build) і
дапісваюцца ў канец core.psarc без сціску (Oodle-сціскальніка з адкрытым кодам
няма); у TOC мяняюцца іх запісы і блокі (psarc.layout) — на месцы, арыгінальныя
байты TOC — у core.psarc.parts (AppendTarget). Блокі гэтых табліц у табліцы блокаў
ідуць запар — новыя табліцы дзеляць іх паміж сабой.
"""
from __future__ import annotations

import os

from ...config import Loc
from ...install.target import append_to
from . import psarc, text2
from .common import TABLES, read_table, reader, sec, target, text2_path


def tables_of(game_dir: str, s: dict, payload: dict, log) -> tuple[psarc.Toc, list[tuple[psarc.Entry, bytes]]]:
    t = target(game_dir, s)
    read = reader(t)
    toc = psarc.read_toc(read)
    out = []
    for tab in s.get("tables", TABLES):
        data = read_table(read, toc, s["target"], tab)
        have = text2.parse(data)
        rows = payload["strings"].get(tab, {})
        new = {int(k, 16): v for k, v in rows.items() if v and int(k, 16) in have}
        built = text2.build(data, new)
        log(f"  {tab}: радкоў перакладу {len(new)} з {len(have)}"
            + (f"; ключоў, якіх няма ў гульні: {len(rows) - len(new)}" if len(rows) > len(new) else "")
            + f"; {len(data)} → {len(built)} байт")
        out.append((psarc.find(toc, text2_path(s["target"], tab)), built))
    return toc, out


def apply(game_dir: str, payload: dict, out: str | None = None, log=print) -> dict:
    s = payload["naughty_dog"]
    log("Чытаю тэкст гульні…")
    toc, new = tables_of(game_dir, s, payload, log)
    t = target(game_dir, s)
    pos, items = t.size(), []
    for e, data in new:
        items.append((e, len(data), pos))
        pos += len(data)
    patches = psarc.layout(toc, items)
    dst, offsets = append_to(t, out, [data for _, data in new], patches=patches)
    if offsets != [off for _, _, off in items]:
        raise SystemExit(f"{dst}: даныя запісаны не там, дзе чакалася")
    log(f"→ {dst}")
    return {"written": [os.path.basename(dst)]}


def payload(loc: Loc) -> dict:
    s = sec(loc)
    return {"naughty_dog": {"psarc": s.get("psarc", "build/pc/main/core.psarc"), "target": s["target"],
                            "tables": list(s.get("tables", TABLES))},
            "source_lang": loc.source_lang}


def check_path(payload: dict) -> str:
    return payload["naughty_dog"].get("psarc", "build/pc/main/core.psarc")


def restore(game_dir: str, payload: dict, log=print):
    t = target(game_dir, payload["naughty_dog"])
    if any(os.path.exists(t.path + ext) for ext in (".bel", ".parts")):
        log(f"  {os.path.basename(t.path)}: {t.restore()}")
    else:
        log("  пераклад не ўсталяваны")


def installed(game_dir: str, payload: dict) -> bool:
    return target(game_dir, payload["naughty_dog"]).installed()
