# Rust и RustTweaker на Linux

Практический опыт запуска Steam-версии Rust и купленного RustTweaker 2.2.2 на
CachyOS через Proton, проверенный **16 сентября 2026 года**. Rust запускается
без Easy Anti-Cheat и поэтому может подключаться только к EAC-unsecure серверам.
RustTweaker авторизуется, открывает основной интерфейс и меняет конфигурацию
установленного Rust после исправления WMI и композиции WebView2.

Это не обход античита. Локально включить доверенную EAC-сессию для Rust под
Proton не удалось и не должно подменяться эмуляцией успешной проверки. Доступ к
защищённым официальным и premium-серверам остаётся недоступен, пока Facepunch и
EAC не включат поддержку Proton для используемой сборки.

## Проверенная конфигурация

| Компонент | Значение |
|---|---|
| Система | CachyOS, Linux `7.2.4-3-cachyos`, x86-64 |
| Steam App ID | `252490` |
| Rust build ID | `25231061` |
| Proton | Experimental `11.0-20260910b` |
| RustTweaker | `2.2.2+0714d1d7c566b743689c94c14e7c81f07a234910` |
| WebView2 Runtime | комплектный `141.0.3537.99` |
| Steam | обычная, не Flatpak-установка в `$HOME/.local/share/Steam` |
| Префикс | `$HOME/.local/share/Steam/steamapps/compatdata/252490/pfx` |
| Каталог RustTweaker | `C:\Program Files (x86)\RustTweaker` внутри префикса Rust |

Описанные пути нужно адаптировать для Flatpak Steam, другой Steam Library или
другой версии Proton. Не копируйте абсолютный путь `/home/user` с проверенной
машины: используйте собственный `$HOME`.

## 1. Что происходит с EAC

Наличие поддержки Easy Anti-Cheat в Proton не означает автоматическую работу
каждой EAC-игры. [Документация Steamworks](https://partner.steamgames.com/doc/steamhardware/proton)
требует, чтобы издатель включил Linux как клиентскую платформу, активировал
Unix-модуль EAC и опубликовал его рядом с Windows-модулем в игровом depot.
Игрок не может выполнить эти действия за издателя.

Facepunch прекратила выпуск Linux-клиента Rust в 2019 году и прямо называла
Proton неподдерживаемым вариантом, работающим без EAC. В более позднем
сообщении разработчики подтвердили, что поддержку Proton для EAC ещё не
включили и не обещают конкретный срок:

- [Updated Linux Plans, 2019](https://rust.facepunch.com/news/updated-linux-plans);
- [The Lumberjack — EAC and Proton](https://rust.facepunch.com/news/the-lumberjack).

В проверенном запуске загрузчик EAC пытался получить Unix/Linux client module,
но сервер EAC/CDN отвечал `HTTP 403`. Это согласуется с отсутствием
опубликованного или разрешённого модуля для Rust, а не с отсутствием ещё одного
локального установщика.

Поэтому следующие действия не решают задачу:

- установка Windows-службы EAC в префикс Wine;
- `repair` через `EasyAntiCheat_EOS_Setup.exe`;
- копирование EAC из другой игры;
- подмена DLL, ответа bootstrapper или результата проверки;
- замена версии Proton без изменения серверной конфигурации игры.

Последние три варианта дополнительно создают риск нарушения целостности клиента
и блокировки учётной записи. Linux-сборка **Rust Dedicated Server** также не
является Linux-клиентом игры и не добавляет клиентский EAC.

Тысячи упоминаний игры на Linux могут относиться к EAC-unsecure серверам,
облачному/удалённому Windows-компьютеру, старым версиям или другим EAC-играм,
для которых издатель отдельно включил Proton.

## 2. Запуск Rust без EAC

Facepunch официально использует `RustClient.exe` для диагностики запуска без
EAC. Такой клиент допускается только на unsecure-серверы; они могут не
показываться в обычном браузере серверов. См. инструкцию
[Launching Rust with EAC disabled](https://support.facepunchstudios.com/hc/en-us/articles/15041503601437-Launching-Rust-with-EAC-disabled-RustClient-exe).

В **Steam → Rust → Свойства → Параметры запуска** установлено:

```text
bash -c 'exec "${@/Rust.exe/RustClient.exe}"' -- %command%
```

Команда сохраняет подготовленное Steam/Proton окружение, но заменяет
`Rust.exe` на `RustClient.exe`. После обновления проверьте, что Steam по-прежнему
передаёт в команду именно `Rust.exe` и что файл `RustClient.exe` существует в
каталоге игры.

Для возврата к штатному запуску очистите поле параметров запуска. Это вернёт
EAC-wrapper, но само по себе не включит поддержку Rust EAC в Proton.

Проверка активного процесса:

```bash
pgrep -af 'RustClient.exe|Rust.exe|EasyAntiCheat'
```

Unsecure-сервер можно открыть из консоли Rust клавишей `F1` и командой
`connect адрес:порт`. Актуальный тестовый адрес Facepunch лучше брать из
официальной статьи выше, а не сохранять навсегда в конфигурации.

## 3. Установка RustTweaker в префикс Rust

RustTweaker должен видеть ту же Windows-среду и ту же установку игры, поэтому
он установлен в уже созданный префикс App ID `252490`, а не в отдельный Wine
prefix.

Закройте Rust и RustTweaker. Запустите собственный купленный установщик:

```bash
steam_root="$HOME/.local/share/Steam"
compat_data="$steam_root/steamapps/compatdata/252490"
proton="$steam_root/steamapps/common/Proton - Experimental/proton"

STEAM_COMPAT_DATA_PATH="$compat_data" \
STEAM_COMPAT_CLIENT_INSTALL_PATH="$steam_root" \
SteamAppId=252490 SteamGameId=252490 \
  "$proton" run "$HOME/Downloads/RustTweakerSetup.exe"
```

Оставьте штатный каталог установки
`C:\Program Files (x86)\RustTweaker`. В интерфейсе путь к Rust для стандартной
Steam Library имеет вид:

```text
Z:\home\ИМЯ_ПОЛЬЗОВАТЕЛЯ\.local\share\Steam\steamapps\common\Rust
```

RustTweaker 2.2.2 содержит собственный fixed-version WebView2 Runtime, поэтому
отдельный Evergreen WebView2 для этой версии не потребовался.

## 4. HWID_ERROR: восстановление WMI

При первом запуске RustTweaker получал `HWID_ERROR`: .NET-код запрашивает через
WMI значения `UUID`, `ProcessorId`, серийный номер BaseBoard и BIOS, а в
префиксе Proton отсутствовал `wminet_utils.dll` в ожидаемых каталогах .NET.

Файлы уже поставляются системным пакетом Wine. Для 64- и 32-битного .NET их
нужно установить раздельно:

```bash
steam_root="$HOME/.local/share/Steam"
prefix="$steam_root/steamapps/compatdata/252490/pfx"

install -Dm644 /usr/lib/wine/i386-windows/wminet_utils.dll \
  "$prefix/drive_c/windows/Microsoft.NET/Framework/v4.0.30319/wminet_utils.dll"
install -Dm644 /usr/lib/wine/x86_64-windows/wminet_utils.dll \
  "$prefix/drive_c/windows/Microsoft.NET/Framework64/v4.0.30319/wminet_utils.dll"
```

На multilib-дистрибутиве проверьте наличие обоих исходных файлов. Не копируйте
одну архитектуру в оба каталога. После исправления журнал показал четыре
непустых компонента HWID вместо `HWID_ERROR`, и авторизация прошла.

Wine может вернуть синтетические или неполные DMI-значения, например строку
`Serial number` для BIOS. Для RustTweaker существенно, что запрос стабильно
возвращает набор значений; это не превращает Wine WMI в точный аппаратный
инвентарь.

## 5. Почему была видна только шапка окна

После исправления WMI появлялась рамка RustTweaker с логотипом, языком, кнопкой
справки и кнопками окна, но центральная область оставалась чёрной. Это не был
отказ сервера авторизации.

Диагностика дала следующие результаты:

1. WebView2 открыл локальные маршруты `https://app.local/index.html#/login` и
   `#/help?guest=1`.
2. Через Chrome DevTools Protocol в DOM были видны заголовок, поля почты и
   пароля, регистрация и кнопка входа через Steam. Элементы имели нормальные
   размеры, координаты, `visibility` и `opacity`.
3. `Page.captureScreenshot` из самого WebView2 показывал полностью
   отрисованную форму, хотя снимок WPF-окна оставался чёрным.
4. В дереве Win32 присутствовали `Chrome_WidgetWin_1` и
   `Chrome_RenderWidgetHostHWND` правильного размера.
5. XAML RustTweaker одновременно использует `AllowsTransparency="True"` у
   верхнего WPF-окна и обычный `Microsoft.Web.WebView2.Wpf.WebView2`, который
   основан на `HwndHost`.

Обычный WebView2 для WPF является дочерним HWND и подвержен WPF airspace
ограничениям; Microsoft отдельно описывает классический контроль и
composition-вариант в
[документации WebView2 для WPF](https://learn.microsoft.com/en-us/microsoft-edge/webview2/platforms/wpf).
Wine не скомпоновал дочерний Chromium HWND с прозрачным layered WPF-окном.

Не помогли:

- `--disable-gpu` и `--disable-gpu-compositing` без хелпера;
- `PROTON_USE_WINED3D=1`;
- виртуальный рабочий стол Wine;
- однократное снятие `WS_EX_LAYERED` внешней программой — WPF возвращал флаг;
- перепаковка `RustTweaker.dll` через Mono.Cecil/dnlib;
- побайтовое изменение BAML: защита RustTweaker проверяет целостность сборки.

Последние попытки подтвердили причину, но не являются способом установки.
Оригинальный `RustTweaker.dll` должен оставаться неизменным. Для проверенной
версии 2.2.2 его SHA-256:

```text
c33aa438f0a50f5095d30d8ecb389ee808be9a722a3fc1eff352416092a0d510
```

## 6. Рабочий WebView-хелпер

Исправление выполнено внешней Win32-программой. Она находит дочернее окно
`Chrome_WidgetWin_1` с заголовком `Vite App`, выводит его из layered WPF parent,
делает owned popup и синхронизирует координаты поверх области WebView. Файлы
RustTweaker, его API, авторизация, HWID и конфигурации не изменяются.

Исходник: [rusttweaker-webview-host.c](https://raw.githubusercontent.com/wiki/noteMASTER11/Mechrevo-Yaoshi-Linux/assets/rusttweaker-webview-host.c).

Скачайте и просмотрите короткий исходник перед сборкой:

```bash
curl -fL \
  https://raw.githubusercontent.com/wiki/noteMASTER11/Mechrevo-Yaoshi-Linux/assets/rusttweaker-webview-host.c \
  -o rusttweaker-webview-host.c
less rusttweaker-webview-host.c
```

Сборка на CachyOS с пакетами `wine`, `clang` и `lld`:

```bash
clang --target=x86_64-w64-windows-gnu \
  -fuse-ld=lld -fno-stack-protector -nostdlib \
  -I/usr/include/wine/windows \
  -isystem/usr/include -isystem/usr/include/x86_64-linux-gnu \
  rusttweaker-webview-host.c \
  -L/usr/lib/wine/x86_64-windows \
  -Wl,/entry:mainCRTStartup,/subsystem:windows \
  -luser32 -lkernel32 -lmsvcrt \
  -o rusttweaker_webview_host.exe
```

Установите результат рядом с RustTweaker:

```bash
steam_root="$HOME/.local/share/Steam"
tweaker="$steam_root/steamapps/compatdata/252490/pfx/drive_c/Program Files (x86)/RustTweaker"

install -m 0755 rusttweaker_webview_host.exe \
  "$tweaker/rusttweaker_webview_host.exe"
```

Не скачивайте неизвестный EXE только по совпадению имени: безопаснее собрать
короткий опубликованный исходник локально.

Хелпер привязан к разметке RustTweaker 2.2.2: WebView имеет поля
`16,64,16,16`. После обновления Tweaker проверьте размеры и класс окна; при
изменении XAML константы позиционирования потребуется обновить.

## 7. Постоянный лаунчер и ярлык

Готовый шаблон: [rusttweaker-launch.sh](https://raw.githubusercontent.com/wiki/noteMASTER11/Mechrevo-Yaoshi-Linux/assets/rusttweaker-launch.sh).

Установка:

```bash
curl -fL \
  https://raw.githubusercontent.com/wiki/noteMASTER11/Mechrevo-Yaoshi-Linux/assets/rusttweaker-launch.sh \
  -o rusttweaker-launch.sh
less rusttweaker-launch.sh
install -Dm755 rusttweaker-launch.sh "$HOME/.local/bin/rusttweaker"
```

Если Steam Library или Proton находятся не в стандартном месте, сначала
исправьте `steam_root` и `proton` в скрипте. Лаунчер запускает хелпер в том же
префиксе, затем RustTweaker. Software-rendering аргументы WebView2 оставлены в
проверенной конфигурации; сами по себе они чёрное окно не исправляют.

Файл `$HOME/.local/share/applications/rusttweaker.desktop`:

```ini
[Desktop Entry]
Type=Application
Name=RustTweaker
Comment=Configure Rust through its Proton prefix
Exec=/home/ИМЯ_ПОЛЬЗОВАТЕЛЯ/.local/bin/rusttweaker
Icon=/home/ИМЯ_ПОЛЬЗОВАТЕЛЯ/.local/share/Steam/steamapps/compatdata/252490/pfx/drive_c/Program Files (x86)/RustTweaker/content/logo.png
Terminal=false
Categories=Game;
StartupNotify=true
StartupWMClass=rusttweaker.exe
```

В `Exec` и `Icon` desktop-файла нельзя использовать `$HOME`; укажите полный
путь. После сохранения:

```bash
update-desktop-database "$HOME/.local/share/applications"
```

Хелпер рисует WebView отдельным owned popup. Поэтому некоторые программы снятия
окон могут сохранить только чёрный базовый WPF-слой, хотя пользователь видит и
может нажимать форму. Для диагностики проверяйте экран либо оба Win32-окна.

## 8. Проверка результата

Проверенный успешный сценарий:

- RustTweaker запускается из ярлыка;
- видна форма входа, а не только шапка;
- обычная авторизация завершается успешно;
- после входа виден основной интерфейс;
- путь к Steam-установке Rust найден через диск `Z:`;
- RustTweaker создаёт и изменяет свои `.cfg` в
  `C:\users\steamuser\AppData\Roaming\RustTweaker`;
- Rust запускается через `RustClient.exe` без EAC.

Сообщение о том, что
`C:\Program Files (x86)\Steam\config\loginusers.vdf` не найден, возможно,
поскольку Linux Steam находится снаружи префикса. В проверенном запуске оно не
помешало выбору каталога Rust, авторизации и работе конфигураций.

## 9. Безопасность журналов RustTweaker

**Не публикуйте каталог `logs/` RustTweaker.** В версии 2.2.2 журнал записывает
строки в шестнадцатеричном представлении, но это кодирование, а не шифрование.
После декодирования в проверенном журнале присутствовали введённые данные
авторизации, компоненты HWID, HTTP-заголовки/cookie и локальные пути.

Ограничьте доступ:

```bash
steam_root="$HOME/.local/share/Steam"
logs="$steam_root/steamapps/compatdata/252490/pfx/drive_c/Program Files (x86)/RustTweaker/logs"

chmod 700 "$logs"
find "$logs" -type f -name '*.log' -exec chmod 600 {} +
```

Перед отправкой диагностического фрагмента декодируйте и вручную удалите
почту, пароль, cookie, HWID, IP и персональные пути. Если журнал уже был
опубликован, считайте пароль и активные сессии скомпрометированными: смените
пароль и завершите другие сеансы.

## 10. Обновления и откат

Обновление Rust может:

- изменить имя стартового EXE и сломать подстановку Steam launch option;
- заменить EAC-компоненты, но не обязательно включить Proton;
- изменить формат игровых конфигов, которыми управляет RustTweaker.

Обновление RustTweaker может изменить версию WebView2, HWND-классы, размеры
полей или защиту сборки. После обновления сначала запустите Tweaker без удаления
старого хелпера и проверьте форму. Если интерфейс снова смещён или пропал,
остановите приложение и пересоберите хелпер после проверки новой разметки.

Для отката WebView-обхода:

1. закройте RustTweaker;
2. верните лаунчер, запускающий только `RustTweaker.exe`;
3. удалите только добавленный `rusttweaker_webview_host.exe`;
4. не удаляйте весь Proton-префикс: в нём находятся настройки и другие
   компоненты Rust.

Для полного удаления RustTweaker сначала сохраните нужные `.cfg`, затем
используйте его штатный uninstall внутри того же Proton-префикса. Проверка
целостности Rust в Steam не управляет файлами, установленными отдельно в
`Program Files (x86)\RustTweaker`.

## Источники

- [Valve: Steam Hardware and Proton — Proton Anti-Cheat Support](https://partner.steamgames.com/doc/steamhardware/proton);
- [Facepunch: Updated Linux Plans](https://rust.facepunch.com/news/updated-linux-plans);
- [Facepunch: The Lumberjack — EAC and Proton](https://rust.facepunch.com/news/the-lumberjack);
- [Facepunch Support: Launching Rust with EAC disabled](https://support.facepunchstudios.com/hc/en-us/articles/15041503601437-Launching-Rust-with-EAC-disabled-RustClient-exe);
- [Microsoft: WebView2 for WPF](https://learn.microsoft.com/en-us/microsoft-edge/webview2/platforms/wpf).
