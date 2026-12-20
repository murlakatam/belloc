# Лаўнчар на Linux

На Linux лаўнчар (`launcher/app.py`) запускаецца з зыходнікаў. Ён шукае гульні
Steam, ставіць, абнаўляе і выдаляе пераклады. Працу праверылі на NixOS з Frostpunk
праз Proton і Steam з nixpkgs (`programs.steam`).

**Перад запускам лаўнчара зачыніце гульню.** Лаўнчар можа аўтаматычна абнавіць
усталяваны пераклад, а на Linux пакуль не правярае, ці запушчаная гульня.

## NixOS

Для NixOS ёсць [старонні пакет і модуль ад murlakatam](https://github.com/murlakatam/belloc/tree/11ab64bf98a6e079456ba97961348224d7181c41).
Спасылка вядзе на асобную версію з форка. У асноўным рэпазіторыі belloc пакуль няма
ўласнага flake.

У гэтай зборцы ёсць залежнасці для Frostpunk, Control Resonant і 007 First Light.
Для астатніх гульняў могуць спатрэбіцца `pyooz` або `UnityPy`, якіх у зборцы няма.

## Іншыя дыстрыбутывы

Патрэбны Python 3.12 або навейшы, git і кампілятар C++ (для `pyooz`). На Ubuntu і Debian
Qt патрабуе яшчэ некалькі сістэмных бібліятэк. Назвы пакетаў залежаць ад версіі дыстрыбутыва.

```sh
sudo apt install git python3-venv g++ libegl1 libgl1 libxkbcommon0 libfontconfig1 libdbus-1-3 libglib2.0-0t64
```

Затым усталюйце і запусціце лаўнчар з усімі рухавікамі.

```sh
git clone https://github.com/stopthatnoise/belloc.git
cd belloc
python3 -m venv .venv
.venv/bin/pip install ".[launcher,unity,glacier,unreal,telltale]"
.venv/bin/python launcher/app.py
```

Рэкамендуем паставіць усе пералічаныя залежнасці. Нават калі вы хочаце перакласці
адну гульню, лаўнчар можа загружаць іншыя рухавікі падчас пошуку гульняў і выбару
папкі ўручную.

## Steam і Proton

- **Дзе гульні.** Лаўнчар чытае `~/.local/share/Steam` (і `~/.steam/steam`) і ўсе
  бібліятэкі з `steamapps/libraryfolders.vdf` — бібліятэка на іншым дыску знойдзецца
  сама. Steam з Flatpak (`~/.var/app/com.valvesoftware.Steam/.local/share/Steam`)
  шукаецца таксама.
- **Proton.** Пераклады зроблены пад Windows-версіі гульняў. BATTLETECH і Pony Island
  маюць і Linux-версію; каб пераклад падышоў, у Steam выберыце для гульні Proton
  («Уласцівасці → Сумяшчальнасць») і дачакайцеся, пакуль Steam перакачае файлы.
- **Мова ў гульні.** Пераклад займае слот адной з моў гульні — лаўнчар піша, якую
  мову выбраць у наладах гульні.
- **Параметры запуску.** «Запусціць гульню» адкрывае `steam://rungameid/<appid>`, таму
  дзейнічаюць «Параметры запуску» гульні ў Steam (напр. `gamemoderun %command%` або
  `prime-run %command%` на ноўтбуках з дзвюма відэакартамі).

## Кэш і налады

- Кэш пакетаў і вокладак ляжыць у `$XDG_CACHE_HOME/belloc` (звычайна `~/.cache/belloc`).
- Налады папак гульняў захоўваюцца ў `$XDG_CONFIG_HOME/belloc/launcher.json`
  (звычайна `~/.config/belloc/launcher.json`). Калі новага файла яшчэ няма, лаўнчар
  прачытае `~/.cache/belloc/launcher.json`. Перад ачысткай старога кэша пераканайцеся,
  што налады ўжо захаваныя ў новай папцы.
- Для абедзвюх зменных XDG патрэбны абсалютныя шляхі.

## Абнаўленне

Сам сябе лаўнчар абнаўляе толькі на Windows (exe). На Linux паласа «Ёсць новы лаўнчар»
мае кнопку «Як абнавіць» — яна вядзе сюды.

Калі вы ўсталявалі лаўнчар праз git і venv, зачыніце яго і выканайце гэтыя каманды ў папцы belloc.

```sh
git pull --ff-only
.venv/bin/pip install ".[launcher,unity,glacier,unreal,telltale]"
.venv/bin/python launcher/app.py
```

Калі вы карыстаецеся пакетам NixOS, абнавіце яго паводле інструкцыі зборкі
і перабудуйце сістэму.

## Тэсты

Для праверкі змен у кодзе выканайце гэтыя каманды ў папцы belloc.

```sh
.venv/bin/pip install ".[lint,launcher,unity,glacier,unreal,telltale]"
PYTHONPATH=core QT_QPA_PLATFORM=offscreen .venv/bin/python -X utf8 -m unittest discover -s tests
```

На Linux магчымыя памылкі ў тэстах `test_tasklist_full_path` і `test_payload_asset`,
якія пакуль разлічаны на шляхі Windows.
