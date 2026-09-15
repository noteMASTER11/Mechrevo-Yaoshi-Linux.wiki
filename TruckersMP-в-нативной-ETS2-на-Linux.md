# TruckersMP с нативной ETS2 в Linux

Официальный клиент TruckersMP рассчитан на Windows. На Linux его можно запускать
через Proton с помощью открытого проекта
[`truckersmp-cli`](https://github.com/truckersmp-cli/truckersmp-cli), не скачивая
второй экземпляр общих данных ETS2. Нативная и Windows-сборки используют одни и
те же `.scs`-архивы; к существующей Steam-установке достаточно добавить
Windows-депо с `bin/win_x64`.

## Проверенная конфигурация

- CachyOS, нативный Steam;
- Euro Truck Simulator 2 `1.60.1.7`;
- TruckersMP `0.7.5.4`;
- `truckersmp-cli` `0.11.0`;
- Proton `11.0-2c`;
- рендерер OpenGL;
- Windows-депо ETS2: `227302`, 11 файлов, около 19 МБ при загрузке и 60,8 МБ
  после установки.

Проверка выполнялась 15 сентября 2026 года. Актуальная версия игры, которую
поддерживает TruckersMP, публикуется в
[`api.truckersmp.com/v2/version`](https://api.truckersmp.com/v2/version).

## Установка truckersmp-cli

На Arch-подобной системе удобно использовать отдельное Python-окружение:

```bash
python -m venv "$HOME/.local/share/truckersmp-cli/venv"
"$HOME/.local/share/truckersmp-cli/venv/bin/python" -m pip install \
  'truckersmp-cli[optional]==0.11.0'

mkdir -p "$HOME/.local/bin"
ln -sfn \
  "$HOME/.local/share/truckersmp-cli/venv/bin/truckersmp-cli" \
  "$HOME/.local/bin/truckersmp-cli"
```

Дополнительный пакет `vdf` позволяет лаунчеру читать конфигурацию нативного
Steam. Пароли в конфигурационные файлы добавлять не нужно.

## Загрузка только Windows-бинарника ETS2

Не следует выполнять `truckersmp-cli update ets2mp` с каталогом по умолчанию:
эта команда создаст отдельную Windows-установку игры и загрузит около 40 ГБ.

Для существующей нативной ETS2 нужен только Windows-депо `227302`. SteamCMD можно
взять из репозитория дистрибутива либо из
[официального архива Valve](https://steamcdn-a.akamaihd.net/client/installer/steamcmd_linux.tar.gz).
Пример с отдельным пользовательским каталогом:

```bash
STEAMCMD_DIR="$HOME/.local/share/truckersmp-cli/steamcmd"
mkdir -p "$STEAMCMD_DIR"
curl -L \
  https://steamcdn-a.akamaihd.net/client/installer/steamcmd_linux.tar.gz \
  | tar -xz -C "$STEAMCMD_DIR"
```

Затем загрузить текущий публичный манифест только нужного депо:

```bash
STEAM_ACCOUNT='имя_аккаунта_Steam'
"$STEAMCMD_DIR/steamcmd.sh" \
  +login "$STEAM_ACCOUNT" \
  +download_depot 227300 227302 \
  +quit
```

SteamCMD запросит пароль локально и при необходимости попросит подтвердить вход
в мобильном Steam Guard. Пароль не нужно помещать в командную строку или скрипт.

Найти скачанный `eurotrucks2.exe` и объединить депо с существующей игрой:

```bash
GAME_DIR="$HOME/.local/share/Steam/steamapps/common/Euro Truck Simulator 2"
WIN_EXE=$(find "$STEAMCMD_DIR" -type f \
  -path '*/app_227300/depot_227302/bin/win_x64/eurotrucks2.exe' \
  -print -quit)

test -n "$WIN_EXE" || { echo 'Windows-депо не найдено'; exit 1; }
DEPOT_DIR=$(dirname "$(dirname "$(dirname "$WIN_EXE")")")
cp -a "$DEPOT_DIR"/. "$GAME_DIR"/

test -f "$GAME_DIR/bin/linux_x64/eurotrucks2"
test -f "$GAME_DIR/bin/win_x64/eurotrucks2.exe"
```

После проверки временный `depot_227302` можно удалить. Общий депо `227301` с
игровыми архивами повторно не загружается.

## Запуск через Proton 11

Для проверенной конфигурации используется следующая команда:

```bash
GAME_DIR="$HOME/.local/share/Steam/steamapps/common/Euro Truck Simulator 2"
PROTON_DIR="$HOME/.local/share/truckersmp-cli/Proton"

"$HOME/.local/bin/truckersmp-cli" \
  --gamedir "$GAME_DIR" \
  --protondir "$PROTON_DIR" \
  --disable-steamruntime \
  start ets2mp
```

`start`, в отличие от `update`, не загружает отдельную копию ETS2. При запуске
он проверяет и при необходимости обновляет только файлы TruckersMP.

На CachyOS вместо отдельного Proton можно проверить установленный compatibility
tool, например `/usr/share/steam/compatibilitytools.d/proton-cachyos-slr`, передав
его путь через `--protondir`. Версия Proton и созданный ею префикс должны быть
совместимы.

## Ошибка входа SEC_E_INTERNAL_ERROR

Пароль TruckersMP может быть правильным, но клиент показывает:

```text
SSL connect error: schannel: initial InitializeSecurityContext failed:
SEC_E_INTERNAL_ERROR (0x80090304)
```

Это отказ TLS-слоя Wine Schannel до проверки пароля. В проверенной конфигурации
его вызывала связка Proton 11 и несовместимого Steam Runtime. Исправление — флаг
`--disable-steamruntime` в каждой команде запуска.

Проблема и решение подтверждены в
[`truckersmp-cli` issue #387](https://github.com/truckersmp-cli/truckersmp-cli/issues/387).
В описании поддержки Proton 11 также отдельно указано, что логин работает без
Steam Runtime: [pull request #389](https://github.com/truckersmp-cli/truckersmp-cli/pull/389).

Лог клиента находится здесь:

```text
~/.local/share/truckersmp-cli/Euro Truck Simulator 2/prefix/pfx/
  drive_c/users/steamuser/Documents/ETS2MP/logs/client_*_log.txt
```

Проверка текущего запуска:

```bash
LOG=$(find \
  "$HOME/.local/share/truckersmp-cli/Euro Truck Simulator 2/prefix/pfx/drive_c/users/steamuser/Documents/ETS2MP/logs" \
  -name 'client_*_log.txt' -type f -printf '%T@ %p\n' \
  | sort -nr | head -1 | cut -d' ' -f2-)
rg 'SSL connect error|SEC_E_INTERNAL_ERROR' "$LOG"
```

После исправления в новом участке лога таких строк быть не должно.

## Ярлык GNOME

Пользовательская обёртка может содержать только стабильные параметры запуска:

```bash
#!/usr/bin/env bash
exec "$HOME/.local/bin/truckersmp-cli" \
  --gamedir "$HOME/.local/share/Steam/steamapps/common/Euro Truck Simulator 2" \
  --protondir "$HOME/.local/share/truckersmp-cli/Proton" \
  --disable-steamruntime \
  start ets2mp
```

Её можно сохранить как `~/.local/bin/truckersmp-ets2` и сделать исполняемой:

```bash
chmod 755 "$HOME/.local/bin/truckersmp-ets2"
```

Desktop-файл `~/.local/share/applications/truckersmp-ets2.desktop`:

```ini
[Desktop Entry]
Type=Application
Version=1.0
Name=TruckersMP (Euro Truck Simulator 2)
Comment=Start TruckersMP through Proton
Exec=/home/user/.local/bin/truckersmp-ets2
Icon=steam_icon_227300
Terminal=true
Categories=Game;
Keywords=ETS2;TruckersMP;Euro Truck Simulator;
StartupNotify=true
```

После создания файла обновить базу ярлыков:

```bash
update-desktop-database "$HOME/.local/share/applications"
```

## Импорт сохранений и настроек

Нативная игра читает данные из:

```text
~/.local/share/Euro Truck Simulator 2
```

TruckersMP в отдельном Proton-префиксе читает их из:

```text
~/.local/share/truckersmp-cli/Euro Truck Simulator 2/prefix/pfx/
  drive_c/users/steamuser/Documents/Euro Truck Simulator 2
```

Игру нужно закрыть перед импортом. Обычно достаточно перенести:

- активный каталог внутри `profiles/`;
- при необходимости `steam_profiles/`;
- верхнеуровневые `config.cfg` и `global_controls.sii`;
- профильные `controls.sii`, `config.cfg`, `config_local.cfg` и каталог `save/`.

Кэш, логи, скриншоты и каталоги `profiles(...).bak` для обычного переноса не
нужны. Если один и тот же профиль используется в нативной игре и TruckersMP, его
следует скопировать в оба указанных каталога.

## Обновление и восстановление

После обновления ETS2 повторите `download_depot 227300 227302`, если версия
`win_x64/eurotrucks2.exe` перестала совпадать с поддерживаемой TruckersMP.
Проверка целостности в Steam восстанавливает штатные Linux-файлы. Она может
удалить или заменить добавленные Windows-файлы; в этом случае достаточно снова
загрузить только депо `227302`.

## Источники

- [TruckersMP — официальный загрузчик и системные требования](https://truckersmp.com/download/)
- [truckersmp-cli — исходный код и документация](https://github.com/truckersmp-cli/truckersmp-cli)
- [truckersmp-cli 0.11.0](https://github.com/truckersmp-cli/truckersmp-cli/releases/tag/0.11.0)
- [Valve Developer Community — SteamCMD](https://developer.valvesoftware.com/wiki/SteamCMD)
- [Schannel SEC_E_INTERNAL_ERROR и Steam Runtime](https://github.com/truckersmp-cli/truckersmp-cli/issues/387)
- [Поддержка Proton 11](https://github.com/truckersmp-cli/truckersmp-cli/pull/389)
