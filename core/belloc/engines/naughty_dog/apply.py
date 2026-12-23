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


def apply(game_dir: str, payload: dict, out: str | None = None, log=print) -> dict:
    s = payload["naughty_dog"]
    t = target(game_dir, s)
    read = reader(t)
    toc = psarc.read_toc(read)
    log("Чытаю тэкст гульні…")
    renames = {tab: {int(k, 16): v for k, v in rows.items()} for tab, rows in s.get("rename", {}).items()}
    tables = []
    for tab in s.get("tables", TABLES):
        data = read_table(read, toc, s["target"], tab)
        have = text2.parse(data)
        rows = payload["strings"].get(tab, {})
        new = {int(k, 16): v for k, v in rows.items() if v and int(k, 16) in have}
        built = text2.build(data, {**new, **renames.get(tab, {})})
        log(f"  {tab}: радкоў перакладу {len(new)} з {len(have)}"
            + (f"; ключоў, якіх няма ў гульні: {len(rows) - len(new)}" if len(rows) > len(new) else "")
            + f"; {len(data)} → {len(built)} байт")
        tables.append((psarc.find(toc, text2_path(s["target"], tab)), built))
    if renames:
        n = 0
        for path in psarc.manifest(read, toc):
            lang, _, tab = path.removeprefix("text2/").partition(".")
            if not path.startswith("text2/") or lang == s["target"] or tab not in renames:
                continue
            e = psarc.find(toc, path)
            tables.append((e, text2.build(psarc.read_entry(read, toc, e), renames[tab])))
            n += 1
        log(f"  назва мовы (rename) — яшчэ ў {n} табліцах іншых моў")
    size = t.size()
    moved, patches = psarc.layout(read, toc, [(e, len(d)) for e, d in tables], size)
    blobs = moved + [d for _, d in tables]
    dst, offsets = append_to(t, out, blobs, patches=patches)
    if offsets[:1] != [size]:
        raise SystemExit(f"{dst}: даныя запісаны не там, дзе чакалася")
    log(f"  перанесена ў канец: {len(moved)} запіс(ы), {sum(map(len, moved))} байт")
    log(f"→ {dst}")
    return {"written": [os.path.basename(dst)]}


def payload(loc: Loc) -> dict:
    s = sec(loc)
    return {"naughty_dog": {"psarc": s.get("psarc", "build/pc/main/core.psarc"), "target": s["target"],
                            "tables": list(s.get("tables", TABLES)),
                            "rename": {t: dict(rows) for t, rows in s.get("rename", {}).items()}},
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
