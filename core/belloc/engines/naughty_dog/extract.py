"""extract: text2/<мова>.* з core.psarc → local/<гульня>/source/."""
from __future__ import annotations

import json
import os

from ... import tables
from ...config import Loc
from .common import read_langs, sec


def write_json(path: str, data):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def extract(loc: Loc, out: str | None = None):
    s = sec(loc)
    out = out or loc.source
    os.makedirs(out, exist_ok=True)
    langs = [loc.source_lang] + [c for c in tables.hint_langs(loc) if c != loc.source_lang]
    texts = read_langs(loc.game_dir, s, [s["langs"][c] for c in langs])
    src = texts[s["langs"][loc.source_lang]]
    # пустыя ў арыгінале радкі не перакладаюцца
    res = {c: {t: {k: texts[s["langs"][c]][t].get(k, "") for k, v in rows.items() if v.strip()}
               for t, rows in src.items()} for c in langs}
    for c in langs:
        write_json(os.path.join(out, f"{c}.json"), res[c])
    write_json(os.path.join(out, "context.json"), {})
    en = res[loc.source_lang]
    meta = {"steam_buildid": loc.steam_buildid(),
            "strings": {c: sum(1 for kv in res[c].values() for v in kv.values() if v) for c in langs},
            "words": sum(len(v.split()) for kv in en.values() for v in kv.values())}
    write_json(os.path.join(out, "meta.json"), meta)
    print(f"радкоў: {meta['strings'][loc.source_lang]} у {len(en)} табліцах "
          f"({', '.join(f'{t} {len(r)}' for t, r in en.items())}), слоў {meta['words']}")
    print("з падказкай: " + ", ".join(f"{c} {meta['strings'][c]}" for c in langs[1:]))
