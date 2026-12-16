# belloc на NixOS з FHS Steam: праект

Мэта: лаўнчар belloc (`launcher/app.py`) запускаецца на NixOS камандай `belloc`, знаходзіць гульні Steam
і ставіць або абнаўляе для іх беларускія пераклады з падпісанага каталога. Пераклады абнаўляюцца з каталога
падчас працы, без перазборкі Nix; перазборка патрэбна толькі тады, калі мяняецца код лаўнчара.

Гэты файл ляжыць у `nix/DESIGN.md` галіны `nix-flake` форка `murlakatam/belloc`. Шляхі без прэфікса —
ад кораня гэтага рэпазіторыя на коміце `cac7e26` (цяперашні `main` асноўнага рэпазіторыя
`stopthatnoise/belloc`). `nixos/` — канфіг NixOS карыстальніка (`~/dotfiles/nixos`, HEAD `e435a6b`,
хост `proartp16`, nixpkgs `f9a75f4`, python 3.14.8). Узор — форк `murlakatam/steam-pa-belarusku`, коміт `020a592`.

## 1. Што паказвае код і замеры

- **Пошук Steam працуе.** Без `winreg` (ImportError) belloc глядзіць `~/.steam/steam` і
  `~/.local/share/Steam`, астатнія бібліятэкі бярэ з `libraryfolders.vdf` (`core/belloc/steam.py:11-35`).
  Цяпер бібліятэка адна, `~/.local/share/Steam`; `/mnt/data` на `proartp16` не змантаваны
  (`nixos/hosts/proartp16/hardware.nix:21`, `:32`). Бібліятэка, дададзеная ў Steam пазней, знойдзецца праз той самы vdf.
- **Пакеты і `launcher.json` — у `~/.cache/belloc/`**, калі няма `$LOCALAPPDATA` (`core/belloc/catalog.py:506-508`,
  `launcher/games.py:26-28`). Запіс у `$HOME`, `/nix/store` не патрэбны. Мяжа: чыстка кэша сцірае папкі гульняў,
  выбраныя ўручную; Steam-гульні знаходзяцца самі, таму гэта не перашкода.
- **Самаабнаўленне само выключанае.** `root_of()` вяртае `None` без `sys.frozen` (`launcher/update.py:64-75`,
  `:106-108`, `:219-222`; `launcher/app.py:908-909`, `:1270-1273`). Застаецца паласа «Ёсць новы лаўнчар →
  Спампаваць» (`app.py:902`, `:926`) — знак, што трэба абнавіць форк (раздзел 5).
- **Windows-код** у `launcher/stub.py` і `update.py` (ярлыкі, `ctypes`) выклікаецца толькі пры `win32` або
  `can_update` (`stub.py:26`, `:87-92`, `update.py:269-401`, `app.py:1272`). На Linux не ламаецца.
- **Перашкода: «ці запушчаная гульня» праз `tasklist.exe`.** Калі яго няма, выключэнне глытаецца і вяртаецца
  `False` (`core/belloc/install/process.py:31-39`; выклікі `games.py:181`, `:196`, `installer/run.py:98`).
  На Linux ахова `Busy` ніколі не спрацоўвае, і ўсталёўка можа перапісаць файлы гульні, якая працуе. Даныя
  не губляюцца («Праверка файлаў» у Steam усё вяртае), але на Windows гэтая ахова ёсць. Выпраўленне — PR 3,
  да першай усталёўкі.
- **Перашкода: подпіс каталога.** `verify()` спачатку імпартуе `Crypto.Math._IntegerNat` і
  `Crypto.PublicKey._ec_lib` толькі дзеля PyInstaller (`catalog.py:145-155`, каментар `:148`); у nixpkgs
  `pycryptodome` 3.23.0, і гэтых модуляў там няма. `fetch()` глытае `ImportError` (`except Exception`, `:275`),
  і лаўнчар піша «праверце інтэрнэт» пры працоўнай сетцы. Сама праверка Ed25519 на 3.23.0 працуе.
  sha256 пакета — `catalog.py:291`, спампоўка — `:298`. Выпраўлена ў PR 1.
- **`steam://rungameid/…`** адкрываецца праз `QDesktopServices.openUrl` (`app.py:564`, `:584`) → `xdg-open` →
  `steam.desktop` (`MimeType=x-scheme-handler/steam`). Працуе па-за FHS.
- **Рэгістр літар.** exe параўноўваецца без уліку рэгістра, `check_path` праз `os.path.exists` з улікам; абодва
  толькі для папак, выбраных уручную (`games.py:55`, `:67`, `:89-93`). Steam-гульня бярэ каталог з appmanifest.
  ext4 і ntfs-3g адрозніваюць рэгістр, і калі шлях у `probe` напісаны не так, як у дэпо, стан перакладу не
  пазнаецца (`games.py:121`). Правяраецца толькі на сапраўднай гульні.
- **Стан `wiped`**: метка ёсць, а нашых файлаў няма — Steam абнавіў або праверыў гульню
  (`core/belloc/install/state.py:52-61`, `games.py:142`). Лаўнчар прапануе «пераставіць», як на Windows.
- **Запуск.** `launcher/*.py` імпартуюць адзін аднаго як модулі верхняга ўзроўню, іконка ляжыць побач
  (`app.py:41-44`, `:51`), усталёўка ідзе ў дачынным працэсе праз `spawn` (`app.py:1130`; у самаправерцы — `:1218`). Таму бярэм
  каталог `launcher/` цалкам і запускаем `python launcher/app.py`.
- **`pyproject.toml` ужо пакуе `belloc` з `core/`** (setuptools, `dependencies = ["pycryptodome"]`,
  `:1-3`, `:11-12`, `:25-26`).

**Proton.** Пад Proton у `steamapps/common/<гульня>` ляжаць тыя самыя Windows-файлы, і рухавікі патчаць іх
як ёсць; prefix (`compatdata`) belloc не чапае. BATTLETECH (637090) і Pony Island (405640) маюць родныя
Linux-зборкі (паводле Steam, не праверана), а пераклад зроблены пад Windows-файлы (`catalog/catalog.json:70`,
`:731`). Для іх — уключыць Proton (Steam → Уласцівасці → Сумяшчальнасць). Датычыцца толькі PR 6.

**Пошук Steam і каталога на Linux правераны.** На галіне PR 1 (`b334ad6`):
`PYTHONPATH=core python3 launcher/main.py list` → `1 — Frostpunk: пераклад не ўсталяваны; можна паставіць 0.9.3`.
Frostpunk усталяваны (`appmanifest_323190.acf`: `buildid "20303936"` = `steam_buildid`, `catalog.json:631`),
рухавік `liquid` — толькі stdlib. Гэта гульня для праверкі PR 3 і PR 4.

## 2. Залежнасці па рухавіках

Каталог: 9 гульняў. Рухавікі грузяць цяжкія бібліятэкі толькі падчас усталёўкі, таму без бібліятэкі
падае толькі ўсталёўка гэтай гульні (`app.py:1165-1175`). Выключэнне — `glacier`: ён імпартуе `lz4` і
`numpy` адразу (`core/belloc/engines/glacier/rpkg.py:32-33`). Таму `numpy` і `lz4` ідуць у пакет з самага
пачатку: без іх `glacier` не імпартуецца і самаправерка не чыстая. Праверана: з pin `f9a75f4` і толькі
`pycryptodome numpy lz4` імпартуюцца ўсе 11 рухавікоў. Версіі — `nix eval` па
`nixosConfigurations.proartp16.pkgs.python3Packages.<p>.version`.

| Гульні | Рухавік | Што імпартуе | У nixpkgs | PR |
|---|---|---|---|---|
| Control Resonant, Frostpunk | northlight, liquid | stdlib (`liquid/__init__.py:56`, `northlight/__init__.py:31`) | ✓ | 2 |
| 007 First Light | glacier | lz4, numpy (`glacier/rpkg.py:32-33`) | ✓ lz4 4.4.5, numpy 2.5.3 | 2 |
| Expedition 33 | unreal-locres | pycryptodome (`unreal_locres/pak.py:54`), pyooz (`pak.py:147-151`), fontTools (`unreal_locres/fonts.py:23-28`) | ✗ pyooz | 5 (умоўны) |
| Indiana Jones | idtech | pyooz (`idtech/resources.py:89`) | ✗ pyooz | 5 (умоўны) |
| Pony Island, Silver Pines, Probably Stolen, BATTLETECH | unity-textasset-csv, unity-localization, battletech-csv | UnityPy, numpy, Pillow, fontTools | ✗ UnityPy + 5 залежнасцяў | 6 (умоўны) |
| акно | — | PySide6 (`pyproject.toml:23`, 6.12.0) | ✓ 6.12.0 | 2 |

- `numpy==2.5.5` у extras (`pyproject.toml:16-20`) чытае толькі `pip`; у Nix бярэм 2.5.3 з pin.
- UnityPy імпартуецца ў `unity/bundles.py:10`, `unity_localization/tmp_fonts.py:27`, `battletech_csv/fonts.py:416`.
  У nixpkgs няма самога UnityPy 1.25.4 і пяці залежнасцяў: texture2ddecoder, etcpak, astc-encoder-py,
  fmod_toolkit (→ pyfmodex), tpk_ar. Астатнія з яго `requires_dist` ёсць: brotli 1.2.0, fsspec 2026.7.0,
  attrs 26.1.0, pillow 12.3.0, lz4 4.4.5.
- pyooz 0.0.8: sdist з адным C++ `Extension`, sha256 `98916331…3adf` супадае з PyPI. Абмежаванне ў
  `core/belloc/oodle.py:1-9` датычыцца распаўсюду exe; зборка з sdist у Nix яго не парушае.

**Wayland.** `qt6.qtwayland` і `wrapQtAppsHook` не патрэбныя: у Qt 6.12 плагін Wayland ляжыць у самім qtbase
(`…-qtbase-6.12.0/lib/qt-6/plugins/platforms/libqwayland.so`). Замер: `python3.withPackages (ps: [ps.pyside6])`
з pin, `QT_PLUGIN_PATH` скінуты → `QGuiApplication.platformName() == "wayland"`.

## 3. Рашэнні

**Лаўнчар працуе па-за FHS Steam.** Альтэрнатыва — `programs.steam.extraPackages` і запуск унутры bwrap. Яна
нічога не дае: лаўнчар толькі чытае і піша файлы ў `~/.local/share/Steam` і адкрывае `steam://` праз xdg-open.
Узору FHS патрэбны, бо Millennium грузіцца ў сам кліент Steam (`nix/module.nix:18-34` узору); тут такой патрэбы няма.

**Nix жыве ў форку, галіна `nix-flake`, як ва ўзоры.** Альтэрнатыва — пакет у `nixos/`, але тады ён адрываецца
ад кода, які пакуе. Зыходнікі — сам рэпазіторый, без `fetchFromGitHub`; версію кода замацоўвае `flake.lock` у
`nixos/`. Галіна адыходзіць ад `cac7e26`, а не ад рэліза 0.7.0 `fed6136`: паміж імі змяніліся толькі
`core/belloc/lint/__init__.py` і `core/belloc/glossary.py` (`git diff --stat fed6136 cac7e26 -- launcher core installer pyproject.toml`),
якія лаўнчар не імпартуе; `VERSION = "0.7.0"` (`games.py:15`).

**Модуля NixOS няма, толькі `packages.default`.** Узору модуль патрэбны, каб падмяніць `programs.steam.package`
(`nix/module.nix:17` узору). belloc не мяняе ні Steam, ні сістэмы: хапае аднаго радка ў `systemPackages`.

**nixpkgs праз `follows`, як ва ўзора** (`nixos/flake.nix:67-70`). Pin ужо мае pyside6 6.12.0.

**`core/` — праз `buildPythonPackage {pyproject = true;}`.** Гэта звычайны спосаб спакаваць Python-пакет
з наяўнага `pyproject.toml`. `src` звужаны праз `lib.fileset` да `pyproject.toml`, `LICENSE`, `core/`, таму
змены ў `catalog/`, `docs/`, `games/` пакет не перазбіраюць.

**Подпіс каталога: `try/except ImportError` вакол двух імпартаў (PR 1, зроблена).** Варыянты: (а) `try`;
(б) перанесці іх у `--hidden-import` — але exe збіраюць два скрыпты (`launcher/build.py:81-89`,
`core/belloc/release.py`), правіць абодва; (в) `pycryptodome` 4.7.0 праз override у Nix — свая зборка C-кода
дзеля модуляў, якія на Linux не патрэбныя. Выбрана (а). Праверка застаецца строгай: `try` ахоплівае толькі
падказкі для PyInstaller, `import_public_key` і `verify` выконваюцца як раней. PyInstaller бачыць імпарты і
ўнутры `try`, exe не мяняецца. `except Exception` у `fetch()` не чапаем: гэта асобнае пытанне.

**Самаабнаўленне не чапаем:** яно ўжо выключанае кодам (раздзел 1).

**Залежнасці — па гульнях.** Спачатку тое, што ёсць у nixpkgs (3 гульні з 9). pyooz + fonttools (+2 гульні)
і UnityPy (6 пакетаў, адзін звязаны з прапрыетарным FMOD) + Pillow — толькі калі вы назавеце такую гульню
(адкрытае пытанне 1).

**«Гульня запушчаная» на Linux — па appid.** Варыянты: (а) нічога не рабіць і папярэдзіць; (б) шукаць exe
гульні ў `/proc/*/cmdline` — Wine паказвае `S:\steamapps\common\Frostpunk\Frostpunk.exe`, літара дыска
залежыць ад бібліятэкі, і для родных Linux-гульняў гэта не працуе; (в) шукаць працэс
`reaper SteamLaunch AppId=<appid>`, праз які Steam запускае кожную гульню. Выбрана (в). Замер: Frostpunk
запушчаны з Steam, `/proc` хоста паказвае
`~/.local/share/Steam/steamrt64/reaper SteamLaunch AppId=323190 -- …`; тое самае ў
`~/.local/share/Steam/logs/gameprocess_log.txt:94`. Увесь ланцуг да `Frostpunk.exe` — у PID namespace хоста.
Мяжа: гульню з папкі, выбранай уручную і запушчанай не праз Steam, праверка не ўбачыць; усе 9 гульняў
каталога маюць `stores.steam`.

Сігнатура `game_running(exe, game, appid=None)`; Windows-галіна не мяняецца. Выклікі перадаюць тое, што ўжо
ёсць: `row["appid"]` (`games.py:97`) у `:181`, `:196`; `payload["steam_appid"]` (`installer/run.py:86`) у `run.py:98`.

```python
if sys.platform != "win32":
    tag = f"AppId={appid}".encode()
    for p in glob.glob("/proc/[0-9]*/cmdline"):
        try:
            args = open(p, "rb").read().split(b"\0")
        except OSError:                 # process exited between glob and open
            continue
        if b"SteamLaunch" in args and tag in args:
            return True
    return False
```

## 4. Форма Nix

```nix
# nix/package.nix: launcher/*.py import each other top-level, so run app.py from its own dir
{lib, python3, writeShellScriptBin}: let
  py = python3.withPackages (ps: with ps; [
    (buildPythonPackage {
      pname = "belloc";
      version = "0.1.0";
      pyproject = true;
      src = lib.fileset.toSource {
        root = ../.;
        fileset = lib.fileset.unions [../pyproject.toml ../LICENSE ../core];
      };
      build-system = [setuptools];
      dependencies = [pycryptodome];
    })
    pyside6
    numpy lz4 # glacier imports them at module level
  ]);
in
  writeShellScriptBin "belloc" ''
    exec ${py}/bin/python ${../launcher}/app.py "$@"
  ''
```

```nix
# flake.nix
{
  description = "belloc: Belarusian game translations launcher for NixOS";
  inputs.nixpkgs.url = "github:nixos/nixpkgs/nixos-unstable";
  outputs = {nixpkgs, ...}: {
    packages.x86_64-linux.default = nixpkgs.legacyPackages.x86_64-linux.callPackage ./nix/package.nix {};
  };
}
```

```nix
# nixos/flake.nix, next to steam-pa-belarusku (:67-70)
belloc = {
  url = "github:murlakatam/belloc/nix-flake";
  inputs.nixpkgs.follows = "nixpkgs";
};

# nixos/modules/nixosModules/packages.nix, with the other inputs.* lines (:9-12);
# `inputs` reaches modules via specialArgs (flake.nix:140-142)
inputs.belloc.packages.${pkgs.stdenv.hostPlatform.system}.default
```

## 5. PR-ы

Асноўнаму рэпазіторыю задалі пытанне, ці патрэбная яму падтрымка Linux, з прапановай, што
карыстальнік правярае і падтрымлівае Linux-частку (спачатку NixOS):
https://github.com/stopthatnoise/belloc/issues/49. Да адказу PR-ы ідуць толькі ў форк; PR-ы ў
`stopthatnoise/belloc` (PR 1 і PR 3, кожны асобнай галінай ад яго `main`, без файлаў Nix) — пасля адказу.
`flake.nix` туды не прапануем: Windows-аўтар не зможа яго падтрымліваць.

**PR 1 — патч `catalog.py` (зроблена).** https://github.com/murlakatam/belloc/pull/1, галіна
`catalog-import-pycryptodome3`, коміт `b334ad6`. Праверка на python 3.14.8 + pycryptodome 3.23.0:
- `PYTHONPATH=core python3 -m unittest tests.test_launcher tests.test_security` — 2 памылкі замест 10;
  засталіся `test_tasklist_full_path` і `test_payload_asset` (шляхі Windows, падалі і да патча);
- `PYTHONPATH=core python3 launcher/main.py list` → `1 — Frostpunk: пераклад не ўсталяваны; можна паставіць 0.9.3`;
- змененае `catalog.json` з сапраўдным `.sig` адкідаецца.

**PR 2 — flake і пакет (`nix-flake`).** `flake.nix`, `flake.lock`, `nix/package.nix`, гэты файл. Ставіцца
паверх PR 1: пасля зліцця PR 1 у `main` форка — `git rebase main` на `nix-flake`. Праверка на той жа
nixpkgs, што і ў сістэме:

```sh
nix build .#default --override-input nixpkgs github:NixOS/nixpkgs/f9a75f41be3a74eab55d3a7679d34ad6cc0da977
T=$(mktemp -d); ./result/bin/belloc --selftest $T/st; echo "exit $?"    # exit 1, гл. ніжэй
for l in northlight unity-localization glacier unity-textasset-csv csv-folder unreal-locres paradox telltale \
  idtech battletech-csv liquid Crypto.Cipher.AES Crypto.Signature.eddsa lz4.block numpy 'подпіс каталога' іконка 'фонавыя справы'
do grep -qx "$l: ok" $T/st.txt || echo "НЕ ok: $l"; done                  # чакаем пусты вывад
grep -cx -e 'працэс усталёўкі: ok (11 рухавікоў)' -e 'каталог: 9 гульняў' $T/st.txt   # чакаем 2
grep ПАМЫЛКА $T/st.txt | cut -d: -f1 | tr '\n' ' '
# чакаем: UnityPy cv2 ooz PIL.Image fontTools.ttLib etcpak texture2ddecoder
```

Гэтыя 7 бібліятэк — для PR 5 і 6, таму код выхаду 1 чаканы (`app.py:1256`). Потым `./result/bin/belloc`
у сесіі Wayland: акно выразнае (не размытае XWayland), Frostpunk у спісе. Нічога не ўсталёўваем.

**PR 3 — `game_running` па appid (`nix-flake`).** Код з раздзела 3, 3 выклікі, `tests/test_process.py`.
Тэст на `unittest`, як увесь `tests/` (`.github/workflows/ci.yml:39`), клас з
`@unittest.skipIf(sys.platform == "win32", …)` па ўзоры `tests/test_launcher_update.py:149`. Без mock:
`p = Popen([sys.executable, "-c", "import time; time.sleep(30)", "SteamLaunch", "AppId=424242"])`,
`self.addCleanup(p.kill)` → `game_running("x.exe", tmp, 424242)` дае `True`, з `424243` — `False`.
- `PYTHONPATH=core python3 -m unittest tests.test_process -v` — зялёны;
- уручную: Frostpunk запушчаны → «Усталяваць» дае «Зачыніце … і паспрабуйце нанова».

CI асноўнага рэпазіторыя ідзе толькі на `windows-latest` (`ci.yml:24`) і гэты тэст прапусціць; Windows-галіну
змены не чапаюць.

**PR 4 — `nixos/`.** Input `belloc` (`follows`) і радок у `packages.nix` (раздзел 4).
- `nixos-rebuild build --flake .#proartp16`; пасля `switch` — `command -v belloc`;
- Frostpunk: «Усталяваць» → у гульні беларуская мова; «Запусціць гульню» адкрывае гульню;
- «Праверыць цэласнасць файлаў» у Steam → лаўнчар паказвае `wiped` → «Пераставіць» вяртае пераклад.

**PR 5 (умоўны, пытанне 1) — pyooz і fonttools (`nix-flake`).** `nix/pyooz.nix`: `buildPythonPackage`,
`fetchPypi` `pyooz 0.0.8`, `hash = "sha256-mJFjMXc0k3ZEg7xkSMnGFmvyRAk5q+d80UBQkDjMOt8="`,
`build-system = [setuptools wheel]`. Праверка: у самаправерцы `ooz: ok`, `fontTools.ttLib: ok`; усталёўка
Expedition 33 або Indiana Jones праходзіць. Зборка pyooz пад python 3.14 не правераная.

**PR 6 (умоўны, пытанне 1) — UnityPy, 5 залежнасцяў і `pillow` (`nix-flake`).** Праверка: `UnityPy: ok`,
`PIL.Image: ok`; для BATTLETECH і Pony Island спачатку Proton (раздзел 1), потым усталёўка выбранай гульні.

Пасля зліцця PR 2, 3, 5, 6 у форк `nixos/` мяняецца толькі `nix flake update belloc`.

**Як трымаць форк свежым** (паласа «Ёсць новы лаўнчар», `app.py:926`, або «патрабуе навейшага лаўнчара»,
`games.py:180`, `catalog.py:285-287`): `git remote add upstream https://github.com/stopthatnoise/belloc`
(пакуль ёсць толькі `origin`), потым на `nix-flake` `git fetch upstream && git rebase upstream/main &&
git push --force-with-lease`, у `~/dotfiles/nixos` — `nix flake update belloc && nixos-rebuild switch`.

## 6. Здагадкі і адкрытыя пытанні

Здагадкі:
- Мэтавы хост — `proartp16`, адзіны ў `nixos/` з `steam-pa-belarusku` (`nixos/flake.nix:157`).
- `steam://rungameid/` ужывае Параметры запуску гульні (`nvidia-offload %command%` для 4070) так, як запуск з
  Steam; гэта паводзіны Steam, не belloc, і бачна ў PR 4.
- BATTLETECH і Pony Island маюць родныя Linux-зборкі — правяраецца ў PR 6.
- Каталог і пакеты застаюцца на GitHub асноўнага рэпазіторыя (`catalog.py:71`).

Адкрытыя пытанні:
1. Якія гульні, акрамя Frostpunk, вы будзеце перакладаць? Ад гэтага залежаць PR 5 і 6.
2. Ці возьме асноўны рэпазіторый Linux-падтрымку (issue #49)? Калі не, PR 1 і PR 3 застаюцца ў форку.
3. Ці патрэбны ярлык у меню праграм (`.desktop` з іконкай, `app.py:51`)? Калі так — `makeDesktopItem` у
   `nix/package.nix`, некалькі радкоў у PR 2.
