"""fonts_report: якія літары нашага тэксту ёсць у шрыфтах гульні (OTF у core.psarc)."""
from __future__ import annotations

import io

from ...config import Loc
from . import psarc
from .common import reader, sec, target

# беларускія літары і знакі, без якіх пераклад не абыдзецца
BELARUSIAN = set(map(ord, "ІіЎўЁё’«»—…")) | set(range(0x410, 0x450))


def fonts_report(loc: Loc, need: set[int] | None = None):
    from fontTools.ttLib import TTFont

    s = sec(loc)
    read = reader(target(loc.game_dir, s))
    toc = psarc.read_toc(read)
    need = need or BELARUSIAN
    for path in s.get("fonts", []):
        cmap = TTFont(io.BytesIO(psarc.read_entry(read, toc, psarc.find(toc, path)))).getBestCmap()
        miss = sorted(c for c in need if c not in cmap and c > 0x20)
        print(f"{path}: гліфаў {len(cmap)}; " + ("усе патрэбныя ёсць" if not miss else
              "няма: " + " ".join(f"{chr(c)} U+{c:04X}" for c in miss)))
