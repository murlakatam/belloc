"""Рухавік naughty-dog на выдуманай «гульні»: core.psarc з маніфестам, табліцамі Text2
eng/rus (common, subtitles) і шрыфтам → extract → наш пераклад →
apply (у папку і ў гульню) → паўтор → Steam абнавіў файл → restore. Блок — 64 байты,
блокі без сціску (ooz не патрэбны).

    python -X utf8 -m pytest tests/test_naughty_dog.py
"""
import hashlib
import io
import json
import os
import shutil
import struct
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "core"))

from belloc import config, tables  # noqa: E402
from belloc.engines import base, naughty_dog  # noqa: E402
from belloc.engines.naughty_dog import psarc, text2  # noqa: E402

BS = 64
STUB = "STUB\0"   # заглушка на зруху 0, на яе не паказвае ні адзін id
SEC = {"psarc": "build/core.psarc", "langs": {"en": "eng", "ru": "rus"}, "target": "rus",
       "tables": ["common", "subtitles"], "fonts": ["fonts/x.otf"],
       "rename": {"common": {"0000000000000007": "Беларуская"}}}


def text2_bytes(rows, shared=()):
    """rows — [(id, тэкст)]; shared — [(id, id_з_тым_жа_радком)]; тэкст None — зрух 0."""
    block, where = bytearray(STUB.encode()), {}
    for i, t in rows:
        if t is None:
            where[i] = 0
        else:
            where[i] = len(block)
            block += t.encode() + b"\0"
    for i, j in shared:
        where[i] = where[j]
    ids = sorted(where)
    return struct.pack("<I", len(ids)) + b"".join(struct.pack("<QQ", i, where[i]) for i in ids) + bytes(block)


EN = {"common": text2_bytes([(1, "Continue"), (2, "New game"), (3, ""), (4, None), (5, "Options " * 6),
                             (7, "Language")],
                            shared=[(6, 2)]),
      "subtitles": text2_bytes([(10, "Line one."), (11, "Line two, which is a little longer.")])}
RU = {"common": text2_bytes([(1, "Дальше"), (2, "Новая"), (3, ""), (4, None), (5, "Опции " * 6),
                             (7, "Язык")],
                            shared=[(6, 2)]),
      "subtitles": text2_bytes([(10, "Раз."), (11, "Два, чуть длиннее.")])}


def font_bytes():
    from fontTools.fontBuilder import FontBuilder
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    chars = "АБВабвІіЎўЁё’«»—…" + "".join(map(chr, range(0x410, 0x450)))
    names = [".notdef"] + [f"u{ord(c):04X}" for c in sorted(set(chars)) if c != "ў"]
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(names)
    fb.setupCharacterMap({int(n[1:], 16): n for n in names[1:]})
    fb.setupGlyf({n: TTGlyphPen(None).glyph() for n in names})
    fb.setupHorizontalMetrics({n: (500, 0) for n in names})
    fb.setupHorizontalHeader()
    fb.setupMaxp()
    fb.setupPost()
    buf = io.BytesIO()
    fb.save(buf)
    return buf.getvalue()


def psarc_bytes(files):
    """files — [(шлях, байты)]; блокі — без сціску, па чарзе."""
    paths = [p for p, _ in files]
    entries = [(b"\0" * 16, "\n".join(paths).encode())] + [(psarc.path_md5(p), d) for p, d in files]
    nblocks = sum(-(-len(d) // BS) for _, d in entries)
    toc_len = 32 + 30 * len(entries) + 2 * nblocks
    toc, bst, data, blk = bytearray(), [], bytearray(), 0
    for md5, d in entries:
        n = -(-len(d) // BS)
        toc += md5 + struct.pack(">I", blk) + len(d).to_bytes(5, "big") + (toc_len + len(data)).to_bytes(5, "big")
        bst += [0] * (n - 1) + [len(d) - (n - 1) * BS] * (n > 0)   # апошні — па памеры, астатнія 0
        bst = [z % BS if z == BS else z for z in bst]
        data += d
        blk += n
    head = struct.pack(">4sHH4sIIIII", b"PSAR", 1, 4, b"oodl", toc_len, 30, len(entries), BS, 0)
    return head + bytes(toc) + struct.pack(f">{len(bst)}H", *bst) + bytes(data)


FILES = [("text2/eng.common", EN["common"]), ("text2/eng.subtitles", EN["subtitles"]),
         ("text2/rus.common", RU["common"]), ("text2/rus.subtitles", RU["subtitles"])]


def key(i):
    return f"{i:016x}"


class NaughtyDogTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.game_dir = os.path.join(self.tmp, "game")
        os.makedirs(os.path.join(self.game_dir, "build"))
        self.write_game()
        game = os.path.join(self.tmp, "games", "demo")
        os.makedirs(game)
        with open(os.path.join(game, "game.json"), "w", encoding="utf-8") as f:
            json.dump({"name": "Demo", "engine": "naughty-dog", "hint_lang": "ru", "naughty_dog": SEC}, f)
        os.environ["BELLOC_LOCAL"] = os.path.join(self.tmp, "local")
        os.makedirs(os.path.join(self.tmp, "local", "demo"))
        with open(os.path.join(self.tmp, "local", "demo", "local.json"), "w") as f:
            json.dump({"game_dir": self.game_dir}, f)
        self.loc = config.load(game)
        with redirect_stdout(io.StringIO()):
            naughty_dog.extract(self.loc)
            tables.sync(self.loc)

    def tearDown(self):
        os.environ.pop("BELLOC_LOCAL", None)
        shutil.rmtree(self.tmp)

    @property
    def path(self):
        return os.path.join(self.game_dir, "build", "core.psarc")

    def write_game(self, files=FILES):
        self.font = font_bytes()
        with open(self.path, "wb") as f:
            f.write(psarc_bytes(files + [("fonts/x.otf", self.font)]))

    def translate(self, words):
        for t, rows in tables.load_all(self.loc).items():
            for r in rows:
                r["bel"] = words.get(r["en"], r["bel"])
            tables.save(self.loc, t, rows)

    def table(self, path, name):
        with open(path, "rb") as f:
            data = f.read()
        read = lambda off, n: data[off:off + n]  # noqa: E731
        return psarc.read_entry(read, psarc.read_toc(read), psarc.find(psarc.read_toc(read), name))

    def sha(self):
        with open(self.path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()

    def test_text2_build(self):
        data = RU["common"]
        self.assertEqual(text2.build(data, {}), data)                 # без змен — байт у байт
        self.assertEqual(text2.parse(data)[6], "Новая")
        self.assertNotIn(4, text2.parse(data))                        # зрух 0 — тэксту няма
        new = text2.build(data, {1: "Працягнуць гульню", 6: "Новая"})
        self.assertTrue(new[text2.index(new)[1]:].startswith(STUB.encode()))  # заглушка засталася
        p = text2.parse(new)
        self.assertEqual((p[1], p[2], p[6], p[5]), ("Працягнуць гульню", "Новая", "Новая", "Опции " * 6))
        idx = dict(text2.index(new)[0])
        self.assertEqual(idx[2], idx[6])                              # тое ж — дзеляць радок
        split = dict(text2.index(text2.build(data, {6: "Новая гульня"}))[0])
        self.assertNotEqual(split[2], split[6])                       # розны тэкст — розныя радкі
        self.assertEqual(idx[4], 0)

    def test_extract(self):
        repo = tables.load_repo(self.loc)
        self.assertEqual(sorted(repo), ["common", "subtitles"])
        self.assertEqual({r["key"] for r in repo["common"]}, {key(i) for i in (1, 2, 5, 6, 7)})   # без пустых
        with open(os.path.join(self.loc.source, "ru.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["subtitles"][key(11)], "Два, чуть длиннее.")

    def test_apply_out(self):
        self.translate({"Continue": "Працягнуць гульню далей", "Line two, which is a little longer.":
                        "Радок другі, крыху даўжэйшы за рускі."})
        before = self.sha()
        out = os.path.join(self.tmp, "out")
        with redirect_stdout(io.StringIO()):
            base.patch(self.loc, naughty_dog, out)
        dst = os.path.join(out, "core.psarc")
        rc, rs = (text2.parse(self.table(dst, f"text2/rus.{t}")) for t in ("common", "subtitles"))
        self.assertEqual(rc[1], "Працягнуць гульню далей")
        self.assertEqual(rc[2], "Новая")                              # не перакладзена — арыгінал
        self.assertEqual(rs[11], "Радок другі, крыху даўжэйшы за рускі.")
        self.assertEqual(rs[10], "Раз.")
        self.assertEqual(rc[7], "Беларуская")
        eng = text2.parse(self.table(dst, "text2/eng.common"))       # іншыя мовы — толькі rename
        self.assertEqual(eng, {**text2.parse(EN["common"]), 7: "Беларуская"})
        self.assertEqual(self.table(dst, "text2/eng.subtitles"), EN["subtitles"])
        self.assertEqual(self.table(dst, "fonts/x.otf"), self.font)
        self.assertEqual(self.sha(), before)                          # гульня не змянілася
        self.assertEqual(sorted(os.listdir(os.path.dirname(self.path))), ["core.psarc"])

    def test_patch_twice_steam_and_restore(self):
        self.translate({"Continue": "Працягнуць"})
        p = base.build_payload(self.loc, naughty_dog)
        orig = self.sha()
        with redirect_stdout(io.StringIO()):
            naughty_dog.apply(self.game_dir, p)
            first = self.sha()
            self.assertTrue(naughty_dog.installed(self.game_dir, p))
            self.assertFalse(os.path.exists(self.path + ".orig"))
            self.assertEqual(text2.parse(self.table(self.path, "text2/rus.common"))[1], "Працягнуць")
            naughty_dog.apply(self.game_dir, p)                       # паўтор — ад арыгінала
            self.assertEqual(self.sha(), first)
            naughty_dog.extract(self.loc)                             # extract з нашага — арыгінал
            with open(os.path.join(self.loc.source, "ru.json"), encoding="utf-8") as f:
                self.assertEqual(json.load(f)["common"][key(1)], "Дальше")
            naughty_dog.restore(self.game_dir, p)
            self.assertEqual(self.sha(), orig)
            self.assertFalse(naughty_dog.installed(self.game_dir, p))

            naughty_dog.apply(self.game_dir, p)
            self.write_game()                                         # Steam вярнуў файл
            self.assertFalse(naughty_dog.installed(self.game_dir, p))
            naughty_dog.apply(self.game_dir, p)                       # аснова — новы файл
            self.assertEqual(self.sha(), first)
            naughty_dog.restore(self.game_dir, p)
            self.assertEqual(self.sha(), orig)

    def test_table_grows(self):
        self.translate({"Continue": "Працягнуць " * 40, "Line one.": "Радок першы, вельмі доўгі. " * 20})
        out = os.path.join(self.tmp, "out")
        with redirect_stdout(io.StringIO()):
            base.patch(self.loc, naughty_dog, out)
        dst = os.path.join(out, "core.psarc")
        with open(self.path, "rb") as f:
            old = f.read()
        with open(dst, "rb") as f:
            new = f.read()
        ro, rn = (lambda d: lambda off, n: d[off:off + n])(old), (lambda d: lambda off, n: d[off:off + n])(new)
        to, tn = psarc.read_toc(ro), psarc.read_toc(rn)
        self.assertGreater(tn.toc_len, to.toc_len)                   # табліца блокаў вырасла
        self.assertGreater(tn.entries[0].offset, to.entries[0].offset)   # маніфест перанесены
        self.assertEqual(psarc.manifest(rn, tn), psarc.manifest(ro, to))
        self.assertEqual(text2.parse(psarc.read_entry(rn, tn, psarc.find(tn, "text2/rus.common")))[1],
                         "Працягнуць " * 40)
        for e in to.entries[1:]:
            if e.md5 not in {psarc.path_md5(f"text2/{x}") for x in ("rus.common", "rus.subtitles", "eng.common")}:
                self.assertEqual(psarc.read_entry(rn, tn, tn.entries[e.i]), psarc.read_entry(ro, to, e))

    def test_path_outside_game(self):
        p = base.build_payload(self.loc, naughty_dog)
        p["naughty_dog"]["psarc"] = "../../etc/passwd"
        with redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
            naughty_dog.apply(self.game_dir, p)
        self.assertEqual(naughty_dog.check_path(base.build_payload(self.loc, naughty_dog)), "build/core.psarc")

    def test_fonts_report(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            naughty_dog.fonts_report(self.loc)
        self.assertIn("ў U+045E", buf.getvalue())
        self.assertNotIn("Ў U+040E", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
