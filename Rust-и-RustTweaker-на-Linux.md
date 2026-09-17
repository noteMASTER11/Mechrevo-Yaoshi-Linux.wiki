# Rust и RustTweaker на Linux

Практический опыт запуска Steam-версии Rust и купленного RustTweaker 2.2.2 на
CachyOS через Proton, проверенный **16 сентября 2026 года**. Rust запускается
без Easy Anti-Cheat и поэтому может подключаться только к EAC-unsecure серверам.
RustTweaker авторизуется, открывает основной интерфейс и меняет конфигурацию
установленного Rust после исправления WMI и композиции WebView2.
Также проверен нативный Rust Dedicated Server для одиночной игры через
`localhost` и приватной игры вдвоём через прямой WireGuard-туннель без EAC.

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

Для обычного ежедневного запуска в лаунчере используется `proton runinprefix`,
а не `proton run`. Это важно не только для скорости запуска: `proton run`
создаёт для каждой внешней программы служебный процесс `steam.exe`. RustTweaker
принимает такой процесс за настоящий Windows Steam и при применении некоторых
настроек вызывает `steam://exit`. В результате нативный Steam открывается,
пытается остановить Rust и RustTweaker ждёт исчезновения собственного
`steam.exe` до тайм-аута. `runinprefix` запускает EXE в том же префиксе без
этого ложного Steam-wrapper.

Установщик RustTweaker по-прежнему можно однократно запускать через
`proton run`, как показано в разделе 3. `runinprefix` нужен именно для
установленного приложения и WebView-хелпера.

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

## 9. Применение настроек открывает Steam или зависает

Симптомы проверенной ошибки:

- после нажатия кнопки применения неожиданно открывается нативный Steam;
- Steam сообщает, что Rust ещё работает, хотя игра уже закрыта;
- RustTweaker зависает примерно на минуту или применение не завершается;
- в списке процессов видны `steam.exe`, в аргументах которых указаны
  `RustTweaker.exe` или `rusttweaker_webview_host.exe`.

Причина не в зависшем Rust. Для части изменений RustTweaker сначала вызывает
собственный `CloseSteam()`. При запуске через `proton run` он обнаруживает
служебные Wine-процессы `steam.exe`, созданные вокруг самого RustTweaker и
WebView-хелпера, принимает их за Steam и начинает ждать их завершения.

Исправление уже включено в опубликованный `rusttweaker-launch.sh`: обе команды
должны заканчиваться так:

```bash
"$proton" runinprefix "$webview_host" &
"$proton" runinprefix "$rust_tweaker"
```

После перезапуска RustTweaker проверьте отсутствие ложных wrapper-процессов:

```bash
ps -eo comm=,args= | grep -E \
  'steam\.exe.*(RustTweaker\\RustTweaker\.exe|rusttweaker_webview_host\.exe)'
```

Нормальный результат — команда ничего не выводит. Настоящий нативный Steam при
этом продолжает работать как Linux-процесс и доступ к его конфигурации не
теряется.

## 10. Не нажимаются групповые переключатели быстрых пресетов

У каждого раздела быстрых пресетов есть трёхпозиционный переключатель:
выключено, смешанное состояние `/` и включено. В RustTweaker 2.2.2 одиночные
переключатели работали, а нажатие точно по `/` группового переключателя ничего
не делало. В консоли WebView2 исключения не было.

Причина находится в минифицированном Vue-компоненте `CustomSwitcher`: координата
клика правильно преобразуется в центральную зону, после чего обработчик
намеренно игнорирует значение `center`. Поэтому это логическая ошибка
обработчика, а не падение JavaScript.

Файл расположен здесь:

```text
C:\Program Files (x86)\RustTweaker\content\assets\CustomSwitcher-*.js
```

Для проверенной сборки имя файла — `CustomSwitcher-BmzRNDCY.js`. Перед правкой
полностью закройте RustTweaker и сделайте резервную копию. В обработчике
`pointerdown` замените:

```javascript
const p=h(l.clientX);x(p)
```

на:

```javascript
const p=h(l.clientX);x(C.value[p]?.value==="center"?C.value.findIndex(_=>_.value==="right"):p)
```

После этого клик по центральному `/` трактуется как выбор правой позиции и
включает все настройки группы. Левая и правая зоны продолжают работать как
раньше. Правка относится к интерфейсу RustTweaker, не к файлам игры или EAC.

Имя бандла и минифицированные имена переменных могут измениться в новой версии
RustTweaker. Обновление приложения также может перезаписать патч. Поэтому после
обновления сначала воспроизведите проблему и не применяйте замену вслепую, если
исходный фрагмент больше не найден.

## 11. Как убедиться, что настройки действительно записаны

RustTweaker сохраняет разные виды параметров в два места:

- игровые console variables — в
  `$HOME/.local/share/Steam/steamapps/common/Rust/cfg/client.cfg`;
- параметры запуска — в `LaunchOptions` для App ID `252490` внутри
  `$HOME/.local/share/Steam/userdata/STEAM_ID/config/localconfig.vdf`.

Поэтому отсутствие конкретной настройки в `LaunchOptions` ещё не означает, что
применение не сработало: например, параметры уведомлений о подборе предметов
записываются в `client.cfg`.

Есть отдельная несовместимость с Linux-командой запуска без EAC из раздела 2.
RustTweaker 2.2.2 разбирает существующие параметры как Windows-аргументы и при
повторной сборке может превратить начало `bash -c ...` в `-bash -c ...`, а
также повредить вложенные кавычки. Настройки при этом записываются, но следующий
запуск Rust через Steam уже может не состояться.

Сначала сравните время изменения файлов с моментом нажатия «Применить»:

```bash
steam_root="$HOME/.local/share/Steam"

stat "$steam_root/steamapps/common/Rust/cfg/client.cfg"
stat "$steam_root"/userdata/*/config/localconfig.vdf
```

Затем проверьте несколько ожидаемых значений, а не только дату файла:

```bash
cfg="$steam_root/steamapps/common/Rust/cfg/client.cfg"
grep -E '^(legs\.enablelegs|client\.clampscreenshake|input\.holdtime|global\.consolescale) ' "$cfg"

grep -n -A8 -B2 'LaunchOptions' \
  "$steam_root"/userdata/*/config/localconfig.vdf
```

После каждого применения убедитесь, что значение для App ID `252490`
начинается с `bash`, а не с `-bash`, и сохраняет конструкцию
`"${@/Rust.exe/RustClient.exe}"`. Если RustTweaker её испортил, откройте
**Steam → Rust → Свойства → Параметры запуска** и восстановите обёртку из
раздела 2. Параметры RustTweaker, которые должны передаваться игре при запуске,
добавляйте после `%command%`, например:

```text
bash -c 'exec "${@/Rust.exe/RustClient.exe}"' -- %command% -graphics.shadowmode "2"
```

Пока RustTweaker не научится сохранять shell-команду без изменений, безопасный
порядок такой: применить твики, проверить оба файла, затем последней операцией
восстановить параметры запуска через интерфейс Steam.

В проверенном применении RustTweaker после повторного чтения показал
`25 on / 0 off / 0 custom`; значения из интерфейса присутствовали в
`client.cfg`, а параметры запуска — в нативном `localconfig.vdf`. Надёжный
критерий успеха — одновременно новое время изменения, ожидаемые значения и
правильное состояние после повторного запуска RustTweaker.

Перед ручным редактированием `localconfig.vdf` полностью закройте Steam: он
может перезаписать файл при завершении. Для обычного применения через
RustTweaker закрывать нативный Steam после перехода лаунчера на `runinprefix`
не требуется.

### Передача готового `client.cfg` на Windows

Применённые RustTweaker значения можно передать другому игроку без установки
самого Tweaker. Исходный файл на Linux:

```text
$HOME/.local/share/Steam/steamapps/common/Rust/cfg/client.cfg
```

На Windows нужно полностью закрыть Rust и RustTweaker, открыть в Steam
**Rust → Управление → Просмотреть локальные файлы**, перейти в `cfg`, сохранить
старый файл как `client.cfg.backup` и положить полученную копию сюда:

```text
<Steam Library>\steamapps\common\Rust\cfg\client.cfg
```

Для стандартной библиотеки это обычно:

```text
C:\Program Files (x86)\Steam\steamapps\common\Rust\cfg\client.cfg
```

Файл не содержит пароль Steam, но переносит все сохранённые клиентские
параметры: графику, звук, интерфейс, чувствительность и прочие console
variables. До отправки полезно вычислить `sha256sum client.cfg`, а после
копирования — проверить ту же сумму на Windows через
`Get-FileHash .\client.cfg -Algorithm SHA256`. Настройки, зависящие от другого
GPU, разрешения или частоты монитора, получатель при необходимости меняет уже
в игре. Нажатие «Применить» в RustTweaker снова перезапишет файл.

### Админские бинды в `keys.cfg`

Клавиатурные привязки находятся отдельно:

```text
$HOME/.local/share/Steam/steamapps/common/Rust/cfg/keys.cfg
```

Для владельца локального сервера проверены такие строки:

```text
bind z noclip
bind x ~meta.exec "global.god 1";meta.exec "global.god 0"
```

`Z` переключает полёт, а `X` циклически включает и выключает неуязвимость.
Обе команды требуют админских прав на сервере. Перед заменой сохраните
`keys.cfg`, поскольку стандартно `Z` меняет хотбар, а `X` пересаживает игрока.
Если файл редактировался при уже запущенном клиенте, перезапустите Rust: текущая
сессия могла загрузить старые бинды или перезаписать файл при завершении.

## 12. Нативный приватный сервер для одного-двух игроков

Rust Dedicated Server имеет официальный Linux depot с App ID `258550`. Он не
требует Proton и скачивается анонимно через SteamCMD. Согласно
[официальной инструкции Facepunch](https://wiki.facepunch.com/rust/Creating-a-server),
для сервера нужно предусмотреть около 15 ГБ свободного места, хотя проверенная
установка занимала примерно 5,5 ГБ.

### Установка сервера

SteamCMD можно держать внутри каталога обычного Steam, а сервер — в той же
Steam Library, что и игры:

```bash
steam_root="$HOME/.local/share/Steam"
steamcmd_root="$steam_root/steamcmd"
server_root="$steam_root/steamapps/common/RustDedicated"

install -d "$steamcmd_root"
curl -fL https://steamcdn-a.akamaihd.net/client/installer/steamcmd_linux.tar.gz \
  -o "$steamcmd_root/steamcmd_linux.tar.gz"
tar -xzf "$steamcmd_root/steamcmd_linux.tar.gz" -C "$steamcmd_root"

"$steamcmd_root/steamcmd.sh" \
  +force_install_dir "$server_root" \
  +login anonymous \
  +app_update 258550 validate \
  +quit
```

В проверенной установке SteamCMD загрузил build ID `25230300`, а
`RustDedicated` оказался нативным 64-битным ELF-файлом. Номер сборки приведён
только для фиксации результата и будет меняться при обновлениях.

Для последующих обновлений повторите последнюю команду SteamCMD при
остановленном сервере. Версия сервера должна соответствовать версии клиента.

### Локальная конфигурация

Готовый запускатель:
[rust-solo-server.sh](https://raw.githubusercontent.com/wiki/noteMASTER11/Mechrevo-Yaoshi-Linux/assets/rust-solo-server.sh).
Он создаёт карту `Procedural Map` размером 2600 с seed `260916`, допускает
двух игроков и хранит мир под identity `solo-local`. Игровой порт `28015/UDP`
привязан к `0.0.0.0`: один и тот же процесс принимает подключения через
`127.0.0.1`, локальную сеть и WireGuard `10.66.66.1`. RCON при этом остаётся
только на `127.0.0.1`.

```bash
curl -fL \
  https://raw.githubusercontent.com/wiki/noteMASTER11/Mechrevo-Yaoshi-Linux/assets/rust-solo-server.sh \
  -o rust-solo-server.sh
less rust-solo-server.sh
install -Dm755 rust-solo-server.sh "$HOME/.local/bin/rust-solo-server"
```

С августа 2025 года insecure-сервер нужно запускать флагом `-insecure`, а
удалённая переменная `server.secure` больше не работает. Это подтверждено в
официальных заметках
[Harder Core](https://rust.facepunch.com/news/harder-core) и
[Maintenance](https://rust.facepunch.com/news/maintenance). Такой режим нужен,
чтобы клиент `RustClient.exe`, запущенный без EAC, мог подключиться. Это
настройка собственного сервера, а не подмена проверки античита.

Текущая сборка несколько раз пишет `Command 'insecure' not found`, как и для
служебных Unity-флагов `batchmode`, `nographics` и `logfile`: общий обработчик
пытается повторно интерпретировать все аргументы как console variables.
Отдельный код открытия сетевого соединения проверяет `-insecure` как startup
switch и отключает secure-режим. Поэтому само по себе это сообщение не означает,
что флаг проигнорирован.

Rust+ для локального сервера не нужен. Его порт отключается отдельным
`server.cfg`:
[rust-solo-server.cfg](https://raw.githubusercontent.com/wiki/noteMASTER11/Mechrevo-Yaoshi-Linux/assets/rust-solo-server.cfg).

```bash
server_root="$HOME/.local/share/Steam/steamapps/common/RustDedicated"
install -Dm644 rust-solo-server.cfg \
  "$server_root/server/solo-local/cfg/server.cfg"
```

Не передавайте `+app.port -1` в командной строке: парсер Rust теряет знак и
превращает значение в положительное `1`. Из `server.cfg` отрицательное значение
читается правильно. Для локального администрирования RCON можно безопасно
привязать только к `127.0.0.1`; пример ниже не публикует его в Tailscale или LAN.

Steam query socket `28016/UDP` в Linux-сборке открывается Steamworks на всех
интерфейсах независимо от `server.ip`. Это не игровой порт: подключения игроков
принимает только адрес, к которому привязан `28015/UDP`. Не настраивайте port
forwarding для `28015` и `28016`; если требуется скрыть даже query-ответы от
локальной сети, дополнительно закройте `28016/UDP` в firewall.

### Прямой WireGuard без реле

Radmin VPN официально поддерживает только Windows. Tailscale кроссплатформенный
и обычно строит прямой канал, но при неудачном NAT traversal переключается на
DERP-реле. В проверенном соединении через реле задержка составляла
`120–140 ms`, поэтому для игры рядом был настроен обычный WireGuard без
стороннего data plane:

```text
Linux / Rust server: 10.66.66.1/24, UDP 51820
Windows / friend:    10.66.66.2/24
Rust game port:      10.66.66.1:28015/UDP
RCON:                127.0.0.1:28017/TCP
```

Такой вариант требует, чтобы хотя бы со стороны Linux можно было принять
входящий UDP. В проверенной сети роутер поддерживал UPnP: внешний
`51820/UDP` был направлен на текущий LAN-адрес Linux и тот же порт. При CGNAT,
без UPnP/PCP и без ручного port forwarding полностью прямой WireGuard может не
установиться — тогда нужен доступный пир с публичным UDP либо реле.

На CachyOS/Arch Linux:

```bash
sudo pacman -S --needed wireguard-tools miniupnpc

install -d -m 700 "$HOME/.config/wireguard-rust"
umask 077
wg genkey | tee "$HOME/.config/wireguard-rust/server-private.key" \
  | wg pubkey > "$HOME/.config/wireguard-rust/server-public.key"
wg genkey | tee "$HOME/.config/wireguard-rust/friend-private.key" \
  | wg pubkey > "$HOME/.config/wireguard-rust/friend-public.key"
```

Закрытый ключ нельзя печатать в журнал, публиковать в wiki или отправлять кому-то
кроме владельца соответствующего пира. Серверный профиль:

```ini
[Interface]
PrivateKey = <SERVER_PRIVATE_KEY>
Address = 10.66.66.1/24
ListenPort = 51820

[Peer]
PublicKey = <FRIEND_PUBLIC_KEY>
AllowedIPs = 10.66.66.2/32
```

Его можно импортировать в NetworkManager и включить автоподключение:

```bash
nmcli connection import type wireguard file server-import.conf
nmcli connection modify server-import \
  connection.id 'Rust Direct' \
  connection.interface-name wg-rust \
  connection.autoconnect yes
nmcli connection up 'Rust Direct'
shred -u server-import.conf
```

Импортируемый профиль WireGuard for Windows:

```ini
[Interface]
PrivateKey = <FRIEND_PRIVATE_KEY>
Address = 10.66.66.2/24

[Peer]
PublicKey = <SERVER_PUBLIC_KEY>
AllowedIPs = 10.66.66.1/32
Endpoint = <PUBLIC_IPV4_LINUX>:51820
PersistentKeepalive = 25
```

`AllowedIPs` намеренно узкие: через туннель идёт только связь двух адресов, а не
весь интернет друга. `PersistentKeepalive = 25` поддерживает NAT-состояние на
Windows-стороне. При смене публичного адреса Linux достаточно обновить только
`Endpoint`. После успешной передачи профиля удалите лишнюю локальную копию
закрытого ключа друга.

UPnP-проброс создаётся на текущий LAN-адрес Linux:

```bash
lan_ip="$(ip route get 1.1.1.1 | sed -n 's/.* src \([^ ]*\).*/\1/p' | head -n1)"
upnpc -e 'Rust Direct WireGuard' -a "$lan_ip" 51820 51820 UDP 0
upnpc -l | grep 51820
```

На некоторых роутерах multicast-discovery не находит IGD, хотя UPnP работает.
Тогда URL устройства из диагностического вывода передаётся явно через
`upnpc -u 'http://АДРЕС_IGD' ...`. Перед автоматизацией убедитесь, что порт
`51820/UDP` не занят чужим пробросом. Проверенный вариант обновлял запись
systemd user timer раз в 10 минут и отказывался заменять конфликтующую запись.

При активном UFW нужны только WireGuard снаружи и игровой порт от известного
пира; RCON наружу не открывается:

```bash
sudo ufw allow in on wlan0 proto udp to any port 51820
sudo ufw allow in on wg-rust from 10.66.66.2 to 10.66.66.1 port 28015 proto udp
```

После handshake друг открывает консоль Rust клавишей `F1`:

```text
client.connect 10.66.66.1:28015
```

Tailscale следует отключать или удалять только после двух проверок: у WireGuard
есть свежий handshake, а друг действительно дошёл до загрузки мира Rust через
`10.66.66.1`. До этого он остаётся безопасным резервным каналом.

#### Диагностика WireGuard и одностороннего ping

На Linux:

```bash
ip -brief address show wg-rust
ip route get 10.66.66.2
sudo wg show wg-rust
ss -lun | grep ':51820 '
ping -O -I wg-rust 10.66.66.2
```

`ping` печатает строку только после ответа. Сообщение `no answer yet`, а после
остановки `packets transmitted, 0 received` означает, что запросы отправлены,
но Windows не вернула Echo Reply. Ключ `-I wg-rust` выбирает интерфейс и адрес
источника; он не обходит firewall удалённой ОС.

В проверке друг успешно пинговал `10.66.66.1`, тогда как Linux не получал ответ
от `10.66.66.2`. Это не неисправность терминала и не доказательство
одностороннего WireGuard: ответы Linux на инициированный Windows ping уже
проходят в обратную сторону. Наблюдение согласуется с отдельной фильтрацией
входящего ICMP на Windows. Первоначальное правило с `-InterfaceAlias` результата
не дало; для исключения несовпадения имени интерфейса следующий диагностический
вариант убирает только это ограничение, сохраняя разрешение строго для
VPN-адреса Linux:

```powershell
Remove-NetFirewallRule -DisplayName "WireGuard ping from Rust host" `
  -ErrorAction SilentlyContinue

New-NetFirewallRule `
  -DisplayName "WireGuard ICMP from 10.66.66.1" `
  -Direction Inbound `
  -Action Allow `
  -Protocol ICMPv4 `
  -IcmpType 8 `
  -RemoteAddress 10.66.66.1 `
  -Profile Any
```

Пока Windows не отвечает на запросы Linux, задержку можно измерить с Windows —
это тот же путь туда и обратно:

```powershell
ping -n 20 10.66.66.1
```

Для просмотра пакетов на Linux:

```bash
sudo tcpdump -ni wg-rust icmp
```

Отсутствие входящего ICMP Echo Reply само по себе не блокирует Rust. Друг
инициирует UDP-сеанс к `10.66.66.1:28015`, а stateful firewall Windows обычно
пропускает ответы сервера как часть этого исходящего обмена. Игровой путь
проверяется отдельно:

```bash
ss -lunp | grep ':28015 '
```

Сервер должен слушать `0.0.0.0:28015`, а не только `127.0.0.1`. Реальный
игровой ping после подключения виден уже в клиенте Rust.

### Запуск через systemd пользователя

Готовый unit:
[rust-solo.service](https://raw.githubusercontent.com/wiki/noteMASTER11/Mechrevo-Yaoshi-Linux/assets/rust-solo.service).
Он не включается автоматически при входе в систему.

```bash
install -Dm644 rust-solo.service \
  "$HOME/.config/systemd/user/rust-solo.service"
systemctl --user daemon-reload
systemctl --user start rust-solo.service
```

Первый запуск генерирует карту и может занять несколько минут. Готовность:

```bash
log="$HOME/.local/share/Steam/steamapps/common/RustDedicated/server/solo-local/server.log"
grep -F 'Server startup complete' "$log"
ss -lunp | grep ':28015'
```

Второй вывод должен показывать `0.0.0.0:28015`: это позволяет принимать и
локальные подключения, и трафик с `wg-rust`. RCON отдельно проверяется командой
`ss -ltnp | grep ':28017 '` и должен оставаться на `127.0.0.1:28017`.
Состояние и остановка:

```bash
systemctl --user status rust-solo.service
systemctl --user stop rust-solo.service
```

Мир, базы и базы данных игроков находятся в:

```text
$HOME/.local/share/Steam/steamapps/common/RustDedicated/server/solo-local
```

Для подключения запустите Rust через `RustClient.exe`, откройте консоль `F1` и
введите адрес WireGuard-сервера:

```text
connect 10.66.66.1:28015
```

Сервер не появится в обычном списке EAC-secure серверов. Это ожидаемо для
`-insecure`; подключение выполняется напрямую.

### Carbon вместо Oxide

Carbon и Oxide нельзя держать в одной установке одновременно. Перед миграцией
сервер нужно остановить и вернуть изменённые Oxide DLL в
`RustDedicated_Data/Managed` к оригинальным файлам Facepunch. Самый простой
воспроизводимый способ — выполнить SteamCMD `app_update 258550 validate`, а затем
распаковать production-сборку Carbon в корень сервера. Подробности есть в
[официальной инструкции по миграции](https://carbonmod.gg/owners/oxide-porting).

Для Linux нужен asset `Carbon.Linux.Release.tar.gz` из production release:

```bash
server_root="$HOME/.local/share/Steam/steamapps/common/RustDedicated"
curl -fL \
  https://github.com/CarbonCommunity/Carbon/releases/download/production_build/Carbon.Linux.Release.tar.gz \
  -o /tmp/Carbon.Linux.Release.tar.gz
tar -xzf /tmp/Carbon.Linux.Release.tar.gz -C "$server_root"
chmod 755 "$server_root/carbon.sh" "$server_root/carbon/tools/environment.sh"
```

Запускатель должен вызывать `carbon.sh`, а не `RustDedicated` напрямую. В
проверенной 16 сентября 2026 года конфигурации использовался Carbon `2.0.259`.
Каталоги отличаются от Oxide:

```text
carbon/plugins/   плагины .cs
carbon/configs/   конфигурации плагинов
carbon/data/      данные, профили и CopyPaste-шаблоны
carbon/lang/      локализации
```

Установленные и проверенные плагины:

- Admin Panel `1.4.8`;
- Admin Radar `5.4.3`;
- Copy Paste `4.3.0`;
- Death Notes `6.5.5`;
- Night Zombies `3.4.3`;
- Raidable Bases Free `3.1.9`;
- RandomRaids `2.0.5` из личной покупки на Codefling.

Платный `RandomRaids.cs` нельзя публиковать в wiki или репозитории. Его следует
копировать из личной загрузки прямо в `carbon/plugins/`.

Night Zombies `3.4.3` использует удалённые методы пула Facepunch. Под Carbon
понадобились две совместимые замены:

```csharp
List<BasePlayer> players = Facepunch.Pool.Get<List<BasePlayer>>();
Facepunch.Pool.FreeUnmanaged(ref players);
```

После правки сервер подтвердил `Loaded plugin Night Zombies v3.4.3`. Оригинал
плагина нужно сохранить перед изменением: при обновлении файл может быть
перезаписан.

### Raidable Bases: шаблоны и автоспавн

Raidable Bases обязательно требует Copy Paste. Одного `RaidableBases.cs`
недостаточно: файлы баз должны лежать строго в каталоге нижнего регистра:

```text
carbon/data/copypaste/
```

Для тестового duo-сервера использовалась бесплатная коллекция
[lLexian/RB_Bases](https://github.com/lLexian/RB_Bases) на commit
`cd7c808f2f4f92cae203868c6b9365aac046e756`. Все 38 JSON-файлов прошли проверку
синтаксиса. Пять активных файлов названы `RaidBase1.json` … `RaidBase5.json`,
потому что эти имена уже записаны в стандартном free-профиле
`carbon/data/RaidableBases/Profiles/RaidBases.json`.

Старый шаблон `3x3x3_beta` вставлялся, но не содержал пригодных контейнеров;
Raidable Bases сообщил `No usable containers found` и выбрал следующую базу.
Его заменили на `3x3x3_betav2_a`. Это важная проверка для любых скачанных
пакетов: успешный CopyPaste ещё не означает, что шаблон годится для события.

Для одного постоянно готового события в `carbon/configs/RaidableBases.json`:

```json
"Always Maintain Max Events": true,
"Max Maintained Events": 1,
"Max Maintained Events (When Deep Sea Is Open)": 1,
"Minimum Required Players Online": 0
```

Рабочий запуск дал 246 потенциальных точек на карте 2600, затем сообщения
`You've successfully pasted the structure` и `RaidBase2 ... 19 items`.
Стандартный free-профиль также включает по два murderer и scientist NPC.

Если Copy Paste зависает на `waiting for Steam definitions`, а журнал повторяет
`SteamServer Connection Failure (NoConnection)`, для шаблонов со `skinid=0`
можно установить режим без скинов:

```json
"Skins (0=no skins, 1=all, 2=no paid skins, 3=allow specified only, 4=block specified only)": 0
```

В Copy Paste `4.3.0` дополнительно потребовался fallback: при `NoSkins` не ждать
пустой `Steamworks.SteamInventory.Definitions`, а продолжать обработку с пустым
массивом. Без этого поддерживаемое событие навсегда оставалось в очереди.

### Учебный RandomRaids

Для редкого и мягкого рейда на базу игрока использовались такие параметры:

- максимум один рейд одновременно;
- цель обязана быть онлайн и иметь `randomraids.use`;
- таймер 14 400 секунд, шанс 10% на проверку — математическое ожидание около
  одного события на 40 часов работы сервера;
- только профиль `easy`: три NPC, без дополнительных волн, 75 HP, два выстрела
  ракетами, два взрывных предмета, множитель урона строениям `0.35`, игроку
  `0.5`, `aimConeScale=4`;
- триггеры за убийства NPC и завершение Raidable Bases отключены.

У профилей `medium`, `hard`, `expert` и `nightmare` пороги авторизованных
игроков и блоков подняты до недостижимых значений. Это оставляет их в конфиге
для будущего обучения, но случайный таймер выбирает только `easy`.

### Владелец, права и отрицательные permissions

SteamID64 владельца хранится в:

```text
server/solo-local/cfg/users.cfg
```

Формат:

```text
ownerid <STEAMID64> "имя" ""
```

После запуска Carbon права удобно назначать через серверную консоль или RCON:

```text
c.usergroup add <STEAMID64> admin
c.grant group admin *
```

Wildcard включает также отрицательные флаги. Их нужно отозвать, иначе часть
модов будет вести себя противоположно ожиданиям:

```text
c.revoke group admin randomraids.ignore
c.revoke group admin deathnotes.cantsee
c.revoke group admin deathnotes.suppress
c.revoke group admin deathnotes.seeteamonly
c.revoke group admin raidablebases.banned
c.revoke group admin raidablebases.block.fauxadmin
c.revoke group admin raidablebases.block.filenames
c.revoke group admin raidablebases.notitle
```

Команда `c.show group admin` должна показывать только SteamID владельца. Другу
не нужно выдавать `ownerid`, `moderatorid` или добавлять его в Carbon `admin`.

### Локальный RCON и ярлык консоли

WebSocket RCON привязан только к loopback:

```text
+rcon.ip 127.0.0.1
+rcon.port 28017
+rcon.web 1
+rcon.password <случайный длинный пароль>
```

Пароль хранится отдельно в `~/.config/rust-solo/rcon-password` с правами `0600`.
Создание без вывода секрета в историю команд:

```bash
install -d -m 700 "$HOME/.config/rust-solo"
umask 077
openssl rand -hex 24 > "$HOME/.config/rust-solo/rcon-password"
```

Проверка привязки:

```bash
ss -ltnp '( sport = :28017 )'
```

Допустим только адрес `127.0.0.1:28017`, не `0.0.0.0`, LAN или WireGuard-IP.
Готовый клиент:
[rust-rcon](https://raw.githubusercontent.com/wiki/noteMASTER11/Mechrevo-Yaoshi-Linux/assets/rust-rcon).
Он реализует стандартный WebSocket RCON без внешних Python-библиотек:

```bash
curl -fL \
  https://raw.githubusercontent.com/wiki/noteMASTER11/Mechrevo-Yaoshi-Linux/assets/rust-rcon \
  -o rust-rcon
install -Dm755 rust-rcon "$HOME/.local/bin/rust-rcon"
```

После этого сервером можно управлять без перезапуска:

```bash
rust-rcon status
rust-rcon c.plugins
rust-rcon c.reload RandomRaids
rust-rcon rb.config list
```

Через тот же канал можно вызвать `rbevent`, перезагрузить профиль или выполнить
другие серверные команды. Пароль не передаётся в аргументах процесса и не
попадает в shell history: клиент читает защищённый файл сам.

#### Единый терминальный dashboard

Проверенный 17 сентября 2026 года вариант заменяет два окна единым
pseudo-TUI в стиле btop. Готовый Python/curses-скрипт:
[rust-server-tui](https://raw.githubusercontent.com/wiki/noteMASTER11/Mechrevo-Yaoshi-Linux/assets/rust-server-tui).
Он не требует сторонних Python-пакетов и показывает в одном окне:

- состояние systemd, PID, uptime, игровой listener и готовность RCON;
- CPU, текущую RAM и число задач всей cgroup Rust/Carbon;
- карту, игроков и результат последней RCON-команды;
- состояние `wg-rust`, возраст handshake и счётчики RX/TX;
- живой `server.log` с корректной обработкой truncate и замены файла.

Установка:

```bash
curl -fL \
  https://raw.githubusercontent.com/wiki/noteMASTER11/Mechrevo-Yaoshi-Linux/assets/rust-server-tui \
  -o rust-server-tui
less rust-server-tui
install -Dm755 rust-server-tui "$HOME/.local/bin/rust-server-tui"
```

WireGuard запрещает непривилегированному процессу читать handshake. Не давайте
dashboard доступ к `wg show ... dump`: первая строка dump содержит приватный
ключ интерфейса. Достаточно разрешить только две read-only команды. Создайте
`/etc/sudoers.d/rust-server-tui-wireguard` через `visudo` и замените имя:

```sudoers
ИМЯ_ПОЛЬЗОВАТЕЛЯ ALL=(root) NOPASSWD: /usr/bin/wg show wg-rust latest-handshakes, /usr/bin/wg show wg-rust transfer
```

Проверьте файл командой `sudo visudo -cf
/etc/sudoers.d/rust-server-tui-wireguard`. Это правило не разрешает читать
конфигурацию, приватный ключ или менять интерфейс.

Ярлык должен вызывать Ptyxis напрямую, а не использовать `Terminal=true` и не
запускать второе вложенное окно:

```ini
[Desktop Entry]
Type=Application
Name=Rust Server Console
Comment=Control Rust, Carbon, RCON, logs and resource usage in one terminal dashboard
Exec=ptyxis --new-window --title=Rust Server Control -- /home/ИМЯ_ПОЛЬЗОВАТЕЛЯ/.local/bin/rust-server-tui
Icon=/home/ИМЯ_ПОЛЬЗОВАТЕЛЯ/.local/share/Steam/appcache/librarycache/252490/logo.png
Terminal=false
Categories=Game;
StartupNotify=true
```

Файл на `~/Desktop` сам по себе не регистрирует приложение в меню GNOME. Не
переиспользуйте desktop ID старого лаунчера: запущенный GNOME Shell может
продолжить выполнять закэшированный `Exec`, даже когда файл на диске уже
изменён. Сохраните запись под новым ID и новым отображаемым именем:

```bash
install -Dm755 'Rust Server Console.desktop' \
  "$HOME/.local/share/applications/rust-server-control-tui.desktop"
desktop-file-edit --set-name='Rust Server Control (TUI)' \
  "$HOME/.local/share/applications/rust-server-control-tui.desktop"
update-desktop-database "$HOME/.local/share/applications"
```

Для тематического значка выполните `gtk-update-icon-cache -f -t` для своего
каталога hicolor после установки PNG. Проверочный
`gtk4-launch rust-server-control-tui` должен открыть dashboard. Старый
закэшированный ярлык можно временно обезвредить совместимым wrapper'ом
`rust-server-console`, который делает только `exec rust-server-tui`; прежний
скрипт при необходимости сохраните под именем `rust-server-console-legacy`.

Старый запускатель синхронно создавал вложенный Ptyxis до вызова `systemctl`.
Если до этого не было процесса Ptyxis, первый terminal client не возвращался,
скрипт не доходил до запуска сервера, а ярлык выглядел полностью нерабочим.
Прямой desktop `Exec` устраняет эту зависимость.

Клавиши dashboard:

- `F2` — старт; `F3` — остановка с подтверждением; `F4` — рестарт с
  подтверждением;
- `F5` — обновить состояние; `F6` — включить или приостановить auto-follow;
- `Page Up` / `Page Down` — листать лог; `End` на пустой строке — вернуться к
  свежим строкам;
- `Enter` — отправить введённую команду в RCON; `↑` / `↓` — история команд;
- `F10` — закрыть dashboard, не меняя состояние сервера.

Открытие ярлыка больше не стартует и не перезапускает сервер автоматически.
Это позволяет сначала увидеть состояние, а затем явно нажать `F2` или `F4`.
Закрытие окна также не останавливает сервер.

Старые
[rust-server-console](https://raw.githubusercontent.com/wiki/noteMASTER11/Mechrevo-Yaoshi-Linux/assets/rust-server-console)
и
[rust-server-log](https://raw.githubusercontent.com/wiki/noteMASTER11/Mechrevo-Yaoshi-Linux/assets/rust-server-log)
можно оставить как аварийные CLI-инструменты. Для разовой команды без TUI
используйте `rust-rcon <команда>` напрямую.

Чтобы каталог сервера был рядом с другими закладками GNOME Files, добавьте
строку сразу после нужной записи в `~/.config/gtk-3.0/bookmarks`:

```text
file:///home/user/.local/share/Steam/steamapps/common/RustDedicated Rust Dedicated Server
```

При смене размера карты старые файлы `proceduralmap.<size>.<seed>.*` можно
удалять только при остановленном сервере. Сначала перечислите точные имена и
отправьте только старый размер в корзину через `gio trash`; не удаляйте весь
identity-каталог, поскольку там же находятся `users.cfg`, базы игроков и логи.

## 13. Безопасность журналов RustTweaker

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

## 14. Обновления и откат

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
- [Facepunch Wiki: Creating a server](https://wiki.facepunch.com/rust/Creating-a-server);
- [Facepunch Wiki: Keybinds](https://wiki.facepunch.com/rust/Keybinds);
- [Facepunch Wiki: Useful commands](https://wiki.facepunch.com/rust/useful_commands);
- [Facepunch: Maintenance — removal of `server.secure`](https://rust.facepunch.com/news/maintenance);
- [Tailscale: NAT traversal and firewall ports](https://tailscale.com/docs/reference/faq/firewall-ports);
- [WireGuard: Quick Start и PersistentKeepalive](https://www.wireguard.com/quickstart/);
- [NetworkManager: параметры WireGuard](https://networkmanager.dev/docs/api/latest/settings-wireguard.html);
- [Microsoft: New-NetFirewallRule](https://learn.microsoft.com/en-us/powershell/module/netsecurity/new-netfirewallrule?view=windowsserver2025-ps);
- [Carbon: Oxide Porting](https://carbonmod.gg/owners/oxide-porting);
- [Carbon: production releases](https://github.com/CarbonCommunity/Carbon/releases);
- [uMod: Raidable Bases](https://umod.org/plugins/raidable-bases);
- [uMod: Copy Paste](https://umod.org/plugins/copy-paste);
- [uMod: Admin Radar](https://umod.org/plugins/admin-radar);
- [uMod: Death Notes](https://umod.org/plugins/death-notes);
- [uMod: Admin Panel](https://umod.org/plugins/admin-panel);
- [uMod: Night Zombies](https://umod.org/plugins/night-zombies);
- [Radmin VPN system requirements](https://www.radmin-vpn.com/help/);
- [Microsoft: WebView2 for WPF](https://learn.microsoft.com/en-us/microsoft-edge/webview2/platforms/wpf).
