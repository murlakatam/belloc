"""Тэкст гульняў Naughty Dog на PC (engine = "naughty-dog": The Last of Us Part I).

Секцыя "naughty_dog" у game.json:

  psarc   "build/pc/main/core.psarc"    — архіў з тэкстам і шрыфтамі (адносна папкі гульні)
  langs   {"en": "eng", "ru": "rus"}    — імя мовы ў text2/<мова>.<табліца>: source_lang і падказкі
  target  "rus"                         — мова гульні, якую займае беларуская
  tables  ["common", "subtitles",       — табліцы Text2 кожнай мовы
           "subtitles-systemic"]
  fonts   ["fonts/DINPro-Regular.otf", …] — шрыфты для `belloc fonts`
  rename  {"common": {"<id>": "Беларуская"}} — радкі, якія мяняюцца ў табліцах УСІХ моў
                                        (назва мовы ў спісе моў бярэцца з табліцы мовы меню)

Фарматы: psarc.py (PSARC 1.4, блокі Oodle Kraken — распакоўка pyooz), text2.py
(u32 count, (u64 id, u64 зрух) × count, радкі UTF-8 з NUL). Ключ у CSV — id радка
(16 hex), табліца CSV — табліца Text2. Заўваг для перакладчыка ў гульні няма —
context.json пусты.

apply (apply.py): табліцы мовы target — з нашым тэкстам (дзе яго няма — арыгінал),
у канец core.psarc без сціску (так прасцей і аднолькава на Windows і Linux: Oodle-
сціску з адкрытым кодам няма; +4 МБ на 6 ГБ). Сціск і не дапамог бы з месцам:
нумар блока — на кожныя 64 КБ распакаванага тэксту. Табліца блокаў расце на месца
маніфеста, які пераносіцца ў канец архіва; загаловак, запісы TOC і новы хвост
табліцы — на месцы, з арыгіналам у core.psarc.parts. Абмежавання на даўжыню
перакладу няма. Шрыфты DINPro ўжо маюць І/і/Ў/ў (няма толькі U+02BC — апостраф
пішам U+2019): fonts.py толькі правярае.
"""
from .common import NAME, SECTION  # noqa: F401
from .extract import extract  # noqa: F401
from .apply import payload, check_path, apply, restore, installed  # noqa: F401
from .fonts import fonts_report  # noqa: F401

# усталёўшчык (release.py): Oodle — модуль ooz (пакет pyooz)
PYINSTALLER = ["--collect-all", "ooz",
               "--exclude-module", "UnityPy", "--exclude-module", "cv2", "--exclude-module", "spylls",
               "--exclude-module", "fontTools", "--exclude-module", "PIL"]
