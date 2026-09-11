# Warcraft III 1.31.1 через Wine

Эта страница описывает проверенную установку переносимой сборки Warcraft III
1.31.1 на CachyOS. Игра использует собственный Wine-префикс и комплектный Wine,
поэтому не смешивает настройки с другими Windows-играми.

## Проверенная конфигурация

- каталог игры: `$HOME/Games/WarcraftIII`;
- версия игры: `1.31.1`;
- исполняемый файл: `game_info/data/x86_64/Warcraft III.exe`;
- Wine: `11.0.r0.g6cc805ea`, TkG Staging NTsync;
- видеокарта: NVIDIA GeForce RTX 5080 Laptop GPU;
- система: CachyOS, ядро `linux-cachyos`;
- язык интерфейса и игровых данных: русский (`ruRU`).

Каталог `$HOME/Games` удобно использовать как стандартное место для Wine-игр:
путь находится на ext4, не требует прав администратора и не смешивается с
пользовательскими программами в `$HOME/.local`.

## Проверка и распаковка архива

Перед распаковкой полезно проверить CRC контейнера и убедиться, что архив не
содержит абсолютных путей или компонентов `..`:

```bash
archive="$HOME/Downloads/WarcraftIII_Linux/WarcraftIII.tar.xz"

xz -t "$archive"
tar -tJf "$archive" |
  awk '/(^\/|(^|\/)\.\.($|\/))/ { print "UNSAFE: " $0; bad=1 }
       END { exit bad }'
```

Проверенная сборка имеет единственный корневой каталог `WarcraftIII/`, поэтому
устанавливается без дополнительного уровня вложенности:

```bash
mkdir -p "$HOME/Games"
tar --extract --xz \
  --file="$HOME/Downloads/WarcraftIII_Linux/WarcraftIII.tar.xz" \
  --directory="$HOME/Games" \
  --no-same-owner
```

После распаковки версия читается из `game_info/game_info.txt`, а версия Wine —
командой:

```bash
"$HOME/Games/WarcraftIII/wine/bin/wine" --version
```

В исследованной сборке уже присутствуют готовые `start.sh`, префиксный шаблон,
записи реестра и библиотеки D3D/DXGI. При первом запуске `start.sh` создаёт
`prefix`, импортирует реестр, подключает каталог игры и переносит документы и
сохранения в подкаталог `documents`.

## Русская локаль

Сначала нужно убедиться, что русская локаль действительно существует:

```bash
locale -a | grep -i '^ru_RU\.utf-\?8$'
LANG=ru_RU.UTF-8 LC_ALL=ru_RU.UTF-8 locale charmap
```

Ожидаемый результат второй команды — `UTF-8`. В `locale -a` то же имя может
отображаться как `ru_RU.utf8`; это нормальный эквивалент.

Если локали нет, на Arch Linux/CachyOS нужно раскомментировать
`ru_RU.UTF-8 UTF-8` через `sudoedit /etc/locale.gen`, затем выполнить:

```bash
sudo locale-gen
```

Одного `LANG=ru_RU.UTF-8` для этой переносимой сборки оказалось недостаточно:
игра запускалась на английском, а Wine-префикс содержал `LocaleName=en-US` и
LCID `00000409`. Рабочая обёртка задаёт обе переменные:

```bash
#!/usr/bin/env bash
set -euo pipefail

game_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

cd "$game_dir"
export LANG='ru_RU.UTF-8'
export LC_ALL='ru_RU.UTF-8'

exec "$game_dir/start.sh" "$@"
```

Скрипт сохраняется как `$HOME/Games/WarcraftIII/start-ru.sh` и получает право
на запуск:

```bash
chmod +x "$HOME/Games/WarcraftIII/start-ru.sh"
```

После запуска через эту обёртку Wine записал `LocaleName=ru-RU` и LCID
`00000419`, а интерфейс Warcraft III переключился на русский. Таким образом,
для данной сборки форумная рекомендация `LANG + LC_ALL` подтверждена реальным
запуском. Дополнительный аргумент игры `-locale ruRU` не понадобился.

## Ярлык GNOME

Файл `$HOME/.local/share/applications/warcraft-iii-131.desktop`:

```ini
[Desktop Entry]
Type=Application
Version=1.0
Name=Warcraft III 1.31.1
Comment=Запустить Warcraft III на русском языке
Exec=env LANG=ru_RU.UTF-8 LC_ALL=ru_RU.UTF-8 /home/user/Games/WarcraftIII/start-ru.sh
Path=/home/user/Games/WarcraftIII
Icon=/home/user/Games/WarcraftIII/game_info/icon
Terminal=false
Categories=Game;StrategyGame;
PrefersNonDefaultGPU=true
StartupNotify=true
```

Здесь `/home/user` нужно заменить на домашний каталог фактического
пользователя. После создания ярлыка:

```bash
chmod +x "$HOME/.local/share/applications/warcraft-iii-131.desktop"
desktop-file-validate \
  "$HOME/.local/share/applications/warcraft-iii-131.desktop"
update-desktop-database "$HOME/.local/share/applications"
```

Такой же `.desktop` можно положить в каталог, который возвращает
`xdg-user-dir DESKTOP`.

## Как диагностировался язык

Журнал
`documents/Documents_Multilocale/Warcraft III/Logs/War3Log.txt` подтвердил
запуск нужного 64-битного файла. Текущее состояние префикса проверялось так:

```bash
grep -n '^"Locale\(Name\)\?"=' \
  "$HOME/Games/WarcraftIII/prefix/user.reg"
```

Последовательность наблюдений:

1. с одним `LANG` игра работала, но показывала английский интерфейс;
2. в префиксе оставались `en-US` и `00000409`;
3. добавление `LC_ALL=ru_RU.UTF-8` изменило их на `ru-RU` и `00000419`;
4. повторный запуск дал русский интерфейс и прошёл без проблем.

Это отделяет системную локаль Linux от внутреннего выбора языка Wine: наличие
русских ресурсов в архиве само по себе не гарантирует их выбор игрой.

## WineD3D, DXVK и сообщения Wine

Основной `start.sh` этой сборки запускает D3D11 через WineD3D и сообщает
`DXVK: disabled`. Отдельный `start-dx9.sh` включает комплектный DXVK и добавляет
игре `-graphicsapi Direct3D9`. Поскольку штатный D3D11-вариант прошёл ручную
проверку, менять рендерер только ради «обновления» не требуется.

В диагностическом выводе могут встречаться `fixme`, предупреждения MESA-EGL и
обработанные `assertion failure exception`. Они не являются доказательством
падения сами по себе: в проверенном запуске процесс продолжал работать, окно
игры открылось и пользователь штатно завершил игру. О реальной ошибке следует
судить по исчезновению процесса, диалогу игры, дампу или окончанию
`War3Log.txt` в неожиданном месте.

Комплектный Wine 11.0 немного старше установленного в системе Wine, но собран
специально с TkG Staging/NTsync и согласован с префиксом сборки. Если игра
работает, подмена его системным Wine создаёт больше риска, чем пользы. Обновлять
рантайм стоит только при воспроизводимой проблеме и с резервной копией
префикса.

## Проверенный результат

- архив прошёл проверку CRC и путей;
- игра установлена в `$HOME/Games/WarcraftIII`;
- переносимый префикс успешно создан;
- ярлыки прошли `desktop-file-validate`;
- Wine выбрал NVIDIA GeForce RTX 5080 Laptop GPU;
- Warcraft III 1.31.1 запустился и работал корректно;
- после добавления `LC_ALL` интерфейс стал русским.
