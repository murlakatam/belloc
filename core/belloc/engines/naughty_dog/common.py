"""Агульнае для extract і apply: канфіг, архіў гульні, табліцы Text2."""
from __future__ import annotations

from ...config import Loc
from ...install.paths import inside
from ...install.target import AppendTarget
from . import psarc, text2

NAME = "naughty-dog"

SECTION = "naughty_dog"

TABLES = ["common", "subtitles", "subtitles-systemic"]


def sec(loc: Loc) -> dict:
    return loc.section(SECTION)


def target(game_dir: str, s: dict) -> AppendTarget:
    """core.psarc — 6 ГБ: без .orig, наш тэкст — у канец, TOC — на месцы (.parts)."""
    return AppendTarget(inside(game_dir, s.get("psarc", "build/pc/main/core.psarc")))


def reader(t: AppendTarget) -> psarc.Read:
    """Чытаць арыгінал архіва — нават калі ў ім ужо наш TOC."""
    return lambda off, n: t.original(off, n)


def text2_path(lang: str, table: str) -> str:
    return f"text2/{lang}.{table}"


def read_table(read: psarc.Read, toc: psarc.Toc, lang: str, table: str) -> bytes:
    return psarc.read_entry(read, toc, psarc.find(toc, text2_path(lang, table)))


def key(string_id: int) -> str:
    return f"{string_id:016x}"


def read_langs(game_dir: str, s: dict, langs: list[str]) -> dict[str, dict[str, dict[str, str]]]:
    """{мова: {табліца: {ключ: тэкст}}} з арыгінала архіва; langs — імёны моў гульні."""
    t = target(game_dir, s)
    read = reader(t)
    toc = psarc.read_toc(read)
    return {lang: {tab: {key(i): v for i, v in text2.parse(read_table(read, toc, lang, tab)).items()}
                   for tab in s.get("tables", TABLES)}
            for lang in langs}
