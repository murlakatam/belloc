# The Last of Us Part I — беларускі пераклад

Пераклад гульні **The Last of Us Part I** (Naughty Dog / Iron Galaxy, Steam appid
1888930). Агульныя правілы — [AGENTS.md](../../AGENTS.md) і [docs/](../../docs/);
стыль — [STYLE.md](STYLE.md).

> Нейрапераклад: тэкст перакладзены моўнай мадэллю, чалавекам цалкам не вычытаны.
> Нейрапераклад: мадэль Claude (Anthropic).

## Праца з перакладам

```bash
python -X utf8 -m belloc extract tlou-part-1   # text2/{eng,rus}.* з core.psarc → local/…/source/
python -X utf8 -m belloc sync tlou-part-1      # → translation/{common,subtitles,subtitles-systemic}.csv
python -X utf8 -m belloc patch tlou-part-1 --out local/tlou-part-1/build/patch
python -X utf8 -m belloc fonts tlou-part-1     # літары ў шрыфтах DINPro
```

## Гульня

| | |
|---|---|
| рухавік | Naughty Dog (PC-порт Iron Galaxy); у belloc — `naughty-dog` (`core/belloc/engines/naughty_dog/`) |
| слот | беларуская **на месцы рускай** (`text2/rus.*` у `build/pc/main/core.psarc`); спіс моў зашыты ў exe |
| шрыфты | DINPro (Regular, Medium) ужо маюць І/і/Ў/ў, «» — …; няма U+02BC — апостраф пішам U+2019 |
| аб'ём | 61 773 радкі з тэкстам (common 15 579, subtitles 13 333, subtitles-systemic 32 861), ≈321 тыс. слоў |
| стан | 2026-12-23: рухавік; галоўнае меню, пачатак пралога, пагоня за Робертам, імёны над субтытрамі і частыя баркі — для праверкі ў гульні |

## Як уладкаваны тэкст

Табліца CSV — табліца Text2 гульні, ключ — id радка (16 hex). Заўваг для
перакладчыка ў гульні няма. Разметка — `|gen:…|` (кнопкі), `<br>`, `<font>` (STYLE.md).

| табліца | што |
|---|---|
| `common` | меню, прадметы, нататкі, падказкі |
| `subtitles` | сюжэтныя сцэны |
| `subtitles-systemic` | баркі NPC і кампаньёнаў: шмат аднолькавых радкоў у розных галасах |

## Як пераклад трапляе ў гульню

Табліцы рускай мовы збіраюцца нанова з нашым тэкстам і дапісваюцца ў канец
`core.psarc` без сціску (+≈4 МБ); табліца блокаў архіва расце на месца маніфеста,
які пераносіцца ў канец. Абмежавання на даўжыню перакладу няма. Арыгінальныя байты
таго, што перапісваецца на месцы, — у `core.psarc.parts` (≈250 байт), копіі 6 ГБ няма.

## Праверана ў гульні

- 2026-12-23: перазбораная табліца `common` (даўжэйшыя за рускія радкі, зрухі ўсіх
  наступных) — меню рэндэрыцца, рускі тэкст пасля нашага цэлы, `@@@` няма.
- Літары Ў/І/Ё/’ — рэндэрацца ў меню.
