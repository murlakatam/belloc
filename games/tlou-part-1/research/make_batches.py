"""Пачкі для batches.json: ~TARGET унікальных слоў на пачку (паўторы — па правілах
_repeats, як у core/belloc/batch.py). Радкі ў CSV — у парадку блока радкоў гульні, а ён
ідзе па сцэнах, таму пачка — суседнія сцэны; ключоў сцэн няма, рэжацца па колькасці слоў.

    PYTHONPATH=core python -X utf8 games/tlou-part-1/research/make_batches.py tlou-part-1
"""
import json
import re
import sys

from belloc import config, tables

TARGET = 3000

REPEATS = [
    {"tables": "^common$", "by": ["en", "ru"]},
    {"tables": "^subtitles-systemic$", "by": ["en"]},
]
WAVES = [
    ("u", 1, "Інтэрфейс і нататкі", "common"),
    ("s", 2, "Сюжэт", "subtitles"),
    ("b", 3, "Баркі", "subtitles-systemic"),
]


def clean_words(t: str) -> int:
    t = re.sub(r"\|[a-z0-9:_-]+\||<[^<>]+>", " ", t)
    return len(re.findall(r"[A-Za-z][A-Za-z'’-]*", t))


def main(game: str):
    loc = config.load(game)
    data = tables.load_all(loc)
    seen = set()

    def sig(table, r):
        for i, rule in enumerate(REPEATS):
            if re.search(rule["tables"], table):
                return (i, *[r.get(f, "") for f in rule["by"]])
        return None

    out = {"_about": (f"Пачкі The Last of Us Part I (core/belloc/batch.py), ~{TARGET} унікальных слоў на "
                      "пачку (паўторы — _repeats; генератар — research/make_batches.py). Радкі — у парадку "
                      "сцэн гульні. Хваля 1 (u) — інтэрфейс, прадметы, нататкі (з іх папаўняецца гласарый); "
                      "2 (s) — сюжэтныя субтытры; 3 (b) — баркі (адзін тэкст на ўсе аднолькавыя радкі)."),
           "_repeats": REPEATS}
    for prefix, wave, title, t in WAVES:
        rows = data[t]
        n, start, words, total = 0, 0, 0, 0
        for i, r in enumerate(rows):
            if words >= TARGET:
                out[f"{prefix}{n:02d}"] = {"wave": wave, "title": f"{title} {n} (~{words} слоў)",
                                           "rows": [{"table": t, "slice": [start, i]}]}
                n, start, words = n + 1, i, 0
            if r["en"].strip():
                s = sig(t, r)
                w = 0 if s is not None and s in seen else clean_words(r["en"])
                if s is not None:
                    seen.add(s)
                words += w
                total += w
        if n and words < TARGET // 3:                # кавалак у канцы — у папярэднюю пачку
            n -= 1
            prev = out[f"{prefix}{n:02d}"]
            words += int(re.search(r"~(\d+)", prev["title"])[1])
            start = prev["rows"][0]["slice"][0]
        out[f"{prefix}{n:02d}"] = {"wave": wave, "title": f"{title} {n} (~{words} слоў)",
                                   "rows": [{"table": t, "slice": [start, None]}]}
        print(f"хваля {wave} ({prefix}): пачак {n + 1}, слоў {total}")
    with open(loc.path("batches.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])
