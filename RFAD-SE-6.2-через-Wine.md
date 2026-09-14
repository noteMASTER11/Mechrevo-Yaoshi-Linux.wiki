# RFAD SE 6.2 через Wine

Практический опыт запуска RFAD SE 6.2 на CachyOS, проверенный **14 сентября
2026 года**. После установки игра сначала падала в DirectX-хелпере, затем
показывала красно-синее мерцание с ENB, а без ENB зависала на стартовой сцене
при активации первого квеста. Рабочий результат получен без ENB и с
**Microsoft .NET Framework 4.8 вместо Wine Mono**. Затем низкая производительность
в открытом мире была исправлена подключением **DXVK 3.1 вместо WineD3D**:
пользователь сообщил о ровных **75 FPS вместо 20–23 FPS** при прежнем разрешении
2560×1600, без ENB и FSR. Системный Wine и рабочий префикс сохранены.

Это описание конкретной сборки и конфигурации, а не гарантия совместимости
любого ENB, модпака или версии Wine. Пользователь подтвердил прохождение места
зависания после замены Mono; длительная игровая сессия пока не проверена.

## Проверенная конфигурация

| Компонент | Значение |
|---|---|
| Система | CachyOS, GNOME/Wayland с XWayland |
| Wine | системный `/usr/bin/wine`, `wine-11.17` |
| Ноутбук | MECHREVO YAOSHI, Core Ultra 9 275HX, 32 ГиБ RAM |
| GPU | NVIDIA GeForce RTX 5080 Laptop GPU |
| Каталог игры | `$HOME/Games/RFAD`, раздел ext4 |
| Отдельный префикс | `$HOME/.local/share/wineprefixes/rfad` |
| Игра | Skyrim Special Edition `1.5.97.0`, SKSE для этой версии |
| Сборка | RFAD SE `6.2`, после обновления установлен патч `29.08` |
| Лаунчер | `rfad-launcher.exe`, после самообновления `1.1.6` |
| Менеджер модов | комплектный MO2, профиль `RFAD_SE`, запуск `SKSE` |
| Графический путь | первоначально WineD3D; итоговый рабочий запуск — DXVK 3.1, D3D11 → Vulkan |
| ENB | убран из активной установки вместе с тремя ENB SKSE-плагинами |
| .NET | Microsoft .NET Framework 4.8; .NET 6 сохранён отдельно |

Все команды ниже выполняются **обычным пользователем**, не через `sudo`.
Наличие прав администратора внутри Wine не означает необходимость запуска
Wine от Linux root. Используйте только доверенные установщики и свою копию игры.

## 1. Установка: обычный Inno Setup оказался достаточно быстрым

Исходный каталог: `$HOME/Downloads/RFAD_6_2_Installer`; установщик
`RfaD SE 6.2.exe`, Inno Setup `6.2.2`. Пример запуска в отдельном префиксе:

```bash
mkdir -p "$HOME/Games" "$HOME/.local/state/rfad"
export WINEPREFIX="$HOME/.local/share/wineprefixes/rfad"

wine "$HOME/Downloads/RFAD_6_2_Installer/RfaD SE 6.2.exe" \
  /DIR="Z:\\home\\user\\Games\\RFAD" \
  /LOG="Z:\\home\\user\\.local\\state\\rfad\\install.log"
```

В путях `Z:\home\user\...` замените `/home/user` на реальный домашний каталог.
Если префикса ещё нет, сначала создайте его штатным `wineboot -u` и установите
режим Windows 10 через `winecfg`.

Пользователь выбрал основную игру, ENB, VC++/DirectX и .NET 6; ReShade не
выбирался. Распаковка через Wine работала быстро: журнал показывает начало
установки в `21:12:59` и успешное завершение в `21:24:59` — около **12 минут**.
Поэтому обход через нативный `unarc` здесь **не применялся**. Подробности такого
обхода для действительно медленных установщиков — на странице
[[Быстрая распаковка FreeArc-репаков в Linux]].

В журнале встречались ошибки 64-битного helper при назначении Windows ACL
(`Helper: Response message has wrong size`), но установка завершилась успешно.
Одна такая строка не равнозначна провалу распаковки: проверяйте итоговый статус
и наличие файлов игры.

## 2. Компоненты и лаунчер: WebView2 — отдельная зависимость

В префиксе были установлены:

- VC++ 2015–2022 через `winetricks -q vcrun2022`, x86 и x64;
- комплектный DirectX через `Other/directx/DXSETUP.exe /silent`;
- .NET 6: SDK `6.0.201`, .NET/Windows Desktop Runtime `6.0.3` и `6.0.7`;
- официальный Microsoft Edge WebView2 Runtime x64, проверенная версия
  `153.0.4234.32`.

Лаунчер — приложение Rust/Tauri/Wry с WebView2. **Установка .NET 6 сама по себе
не заменяет WebView2 и не исправляет белое окно его веб-интерфейса.**
Официальный установщик WebView2 брался через ссылку Microsoft
<https://go.microsoft.com/fwlink/p/?LinkId=2124701>.

При стандартном режиме Windows 10 интерфейс лаунчера оставался белым;
диагностика показывала проблемы DirectComposition, включая
`DCompositionCreateDevice3`. В проверенной конфигурации помог отдельный режим
Windows 8 **только для `msedgewebview2.exe`**:

```bash
WINEPREFIX="$HOME/.local/share/wineprefixes/rfad" \
  wine reg add 'HKCU\Software\Wine\AppDefaults\msedgewebview2.exe' \
  /v Version /t REG_SZ /d win8 /f
```

Глобальный режим префикса остался Windows 10. Это экспериментальный обход
конкретной версии Wine/WebView2, а не рекомендация использовать устаревшую
Windows или гарантия работы будущих версий WebView2.

Проверявшиеся `AdditionalBrowserArguments` были удалены перед рабочим запуском;
их добавление в HKLM в этом опыте мешало нормальному старту. Частный Wine с
экспериментальным патчем `ole32/RevokeDragDrop` был собран, но **не использовался
для подтверждённого рабочего запуска**. Приписывать исправление этому патчу нельзя.

После появления интерфейса пользователь штатно скачал обновления через лаунчер.
При его самообновлении возможна ошибка удаления старого EXE, пока старый процесс
ещё работает; в этом опыте повторный запуск после выхода старого процесса решил
проблему. Не удаляйте EXE и не останавливайте обновление посреди записи файлов.

## 3. Первый вылет: встроенный `d3dx11_43` Wine оказался заглушкой

Свежий отчёт находился не в `MO2/crashDumps`, а в:

```text
MO2/overwrite/NetScriptFramework/Crash/Crash_2026_9_14_21-45-16.txt
```

Он содержал стек `kernelbase.dll → d3dx11_43.dll` и название
`D3DX11CreateShaderResourceViewFromFileA`, вызванной ENB для текстуры
`enbseries/enbjitter1.dds`. В исходниках Wine 11.17 эта функция обозначена
как `stub`; адрес возврата в отчёте совпал с участком заглушки. Microsoft DLL
уже присутствовала после установки DirectX, но использовалась встроенная версия.

Точечный override только для Skyrim:

```bash
WINEPREFIX="$HOME/.local/share/wineprefixes/rfad" \
  wine reg add 'HKCU\Software\Wine\AppDefaults\SkyrimSE.exe\DllOverrides' \
  /v d3dx11_43 /t REG_SZ /d native,builtin /f
```

После этого игра перестала падать на данном вызове и дошла до отрисовки.
Не следует заменять Microsoft-версией основную `d3d11.dll` Windows: здесь речь
именно о **вспомогательной `d3dx11_43.dll`**, а не обо всём D3D11-рендерере.

## 4. ENB: ошибки компилятора удалось обойти, мерцание — нет

На экране ENB появились предупреждения `W4300`/`W5300` и настоящая ошибка:

```text
enbeffectpostpass.fx: E5017:
Aborting due to not yet implemented feature:
Flattening conditional blocks with non-discard jump instructions.
```

![Ошибка компилятора ENB](https://raw.githubusercontent.com/wiki/noteMASTER11/Mechrevo-Yaoshi-Linux/assets/rfad-enb-shader-error.png)

Текст ошибки найден в HLSL-компиляторе Wine/vkd3d-shader. ENB DLL импортирует
`D3DCompile` из `D3DCOMPILER_43.dll`; Microsoft-версия компилятора также уже была
установлена. Был добавлен второй per-game override:

```bash
WINEPREFIX="$HOME/.local/share/wineprefixes/rfad" \
  wine reg add 'HKCU\Software\Wine\AppDefaults\SkyrimSE.exe\DllOverrides' \
  /v d3dcompiler_43 /t REG_SZ /d native,builtin /f
```

Тем не менее пользователь наблюдал красно-синее мерцание вместо нормального
фона меню. Само переключение компилятора **не дало рабочего ENB**.

![Красный фон вместо сцены меню с ENB](https://raw.githubusercontent.com/wiki/noteMASTER11/Mechrevo-Yaoshi-Linux/assets/rfad-enb-red-menu.png)

По решению пользователя из активной установки были убраны с сохранением копии:

| Исходное место | Убранные файлы |
|---|---|
| Корень RFAD | ENB `d3d11.dll`, `d3dcompiler_46e.dll`, `enblocal.ini`, `enbseries.ini`, каталог `enbseries/` |
| `MO2/mods/ENB Helper SE/skse/plugins/` | `ENBHelperSE.dll` |
| `MO2/mods/ENB Input Disabler/SKSE/Plugins/` | `ENBInputDisabler.dll` |
| `MO2/mods/ENB Lights For Effect Shaders/SKSE/Plugins/` | `po3_ENBLightForEffectShaders.dll` |

На проверенной машине копия находится в
`$HOME/.local/state/rfad/enb-removed-qGmQD4JK/`, **вне игры и VFS MO2**.
Текстурные, погодные и ESP-моды с ENB в названии оставлены, чтобы не нарушить
зависимости сборки. Не удаляйте всё найденное поиском по слову `enb`:
`d3dx9_42.dll`, SKSE и Engine Fixes также не относятся к убранному ENB-ядру.

После удаления ENB пользователь сразу получил нормальную картинку. Это
подтверждает несовместимость данной ENB-конфигурации с проверенным Wine, но
не доказывает невозможность запуска любых ENB под Linux.

Важно: ENBoost как обход ограничений памяти старого 32-битного Skyrim не следует
переносить на Skyrim SE. Автор ENB отдельно указывает, что SE — x64 и такой
менеджер памяти ему не требуется. Это не обещание бесконечной VRAM и не отмена
потребностей высокодетализированных текстур; здесь просто не было необходимости
оставлять неработающий ENB ради старого 32-битного лимита.

## 5. Главный фикс: .NET Framework 4.8 вместо Wine Mono

Без ENB сцена уже рендерилась, но при активации первого квеста игра замирала:
музыка продолжалась, нажатия не обрабатывались. Свежего crash-отчёта не было.

Последовательные снимки состояния процесса показали:

- главный и графический потоки не накапливали CPU-время;
- загрузка с диска прекратилась, журналы перестали обновляться;
- продолжали работать аудио/служебные потоки;
- восстановление fullscreen и фокуса не вернуло игру к работе;
- дополнительное ожидание несколько минут не помогло.

Это было зависание, а не просто потеря курсора. Живой процесс и музыка не
означают, что основной игровой цикл продолжает исполняться.

Через GDB и восстановление Windows-стека из syscall-frame Wine удалось
локализовать ожидание главного потока в
`libmono-2.0-x86_64.dll → WaitForSingleObjectEx`. Обычный Linux backtrace сначала
показывал только системный стек Wine; сам по себе он не позволял назвать
конкретный мод виновником. Не установлено, какой именно плагин или механизм
синхронизации вызвал ожидание.

В сборке загружены NetScriptFramework и плагины `CustomSkills`,
`GamePlayTweaks`, `GrassControl`, `MainMenuRandomizerSE`. На этом этапе они
использовали **Wine Mono**, несмотря на наличие .NET 6.

**.NET 6 и .NET Framework 4.x — разные семейства рантаймов.** Wine Mono заменяет
старый .NET Framework, а не .NET 6. Наличие SDK/Windows Desktop Runtime 6.0
не доказывает, что старые Framework-плагины работают на Microsoft CLR.

### Резервная копия и установка

Перед заменой были остановлены игра, отладчик, MO2 и лаунчер в префиксе RFAD.
Команда `wineserver -k` ниже закрывает **все приложения именно этого префикса**:
не выполняйте её во время скачивания обновлений или установки.

```bash
export WINEPREFIX="$HOME/.local/share/wineprefixes/rfad"
mkdir -p "$HOME/.local/state/rfad"

wineserver -k
wineserver -w

rfad_backup_dir="$(mktemp -d "$HOME/.local/state/rfad/prefix-before-dotnet48-XXXXXXXX")"
cp -a --reflink=auto "$WINEPREFIX" "$rfad_backup_dir/rfad"

LANG=C.UTF-8 LC_ALL=C.UTF-8 \
  WINE=/usr/bin/wine WINESERVER=/usr/bin/wineserver \
  winetricks -q dotnet48
```

Winetricks удалил Wine Mono, поставил необходимый .NET 4.0, затем официальный
Microsoft .NET Framework 4.8 с проверкой SHA256. Установка завершилась с кодом 0.
На проверенной машине размер резервной копии префикса — около 3.2 ГиБ;
сравнение `rsync -anrc` не выявило отличий. Символические ссылки сохранены,
но внешние каталоги документов/сохранений по ним **не копируются**: для полного
бэкапа их нужно сохранить отдельно.

Winetricks временно меняет режим Windows. После его завершения восстановлен
Windows 10, при этом override Windows 8 для WebView2 сохранён:

```bash
wine reg add 'HKCU\Software\Wine' /v Version /t REG_SZ /d win10 /f
wine reg query 'HKCU\Software\Wine' /v Version
wine reg query 'HKCU\Software\Wine\AppDefaults\msedgewebview2.exe' /v Version
wine reg query 'HKLM\Software\Microsoft\NET Framework Setup\NDP\v4\Full' /v Release
```

Для данной установки `Release=0x80eb1` (`528049`). Не полагайтесь только на
этот ключ: Mono тоже может создавать совместимые записи реестра. Дополнительно
проверены удаление Wine Mono из списка установленных пакетов и реальный CLR.

### Проверка реального CLR

64-битный тест был собран Microsoft-компилятором
`C:\windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe`:

```csharp
using System;

class ClrSmoke
{
    static int Main()
    {
        bool mono = Type.GetType("Mono.Runtime") != null;
        Console.WriteLine("Runtime version: " + Environment.Version);
        Console.WriteLine("Mono runtime: " + mono);
        Console.WriteLine("Core assembly: " + typeof(object).Assembly.Location);
        GC.Collect();
        GC.WaitForPendingFinalizers();
        Console.WriteLine("GC smoke test: passed");
        return mono ? 1 : 0;
    }
}
```

Результат под русской локалью, exit code 0:

```text
Runtime version: 4.0.30319.42000
Mono runtime: False
Core assembly: C:\windows\Microsoft.NET\Framework64\v4.0.30319\mscorlib.dll
GC smoke test: passed
```

В журнале повторного запуска также подтверждены native `mscoree.dll` и
`Framework64\v4.0.30319\clr.dll`. .NET 6.0.3/6.0.7 и Windows Desktop Runtime
сохранились и проверены через `dotnet.exe --list-runtimes`.

**После этой замены пользователь подтвердил: игра заработала и прошла прежнее
место зависания.** Это результат контролируемого теста замены рантайма;
точная внутренняя причина ожидания Mono не была доказана.

## 6. Полноэкранное окно и Alt+Tab

MO2 использует профильные INI. Настройки в
`MO2/profiles/RFAD_SE/SkyrimPrefs.ini` были согласованы с Display Tweaks:

```ini
[Display]
bFull Screen=0
bBorderless=1
iSize W=2560
iSize H=1600
```

В `MO2/mods/SSE Display Tweaks/SKSE/Plugins/SSEDisplayTweaks.ini`:

```ini
[Render]
Fullscreen = false
Borderless = true
Resolution = 2560x1600

[Window]
LockCursor = false
ForceMinimize = true
```

Разрешение замените на нужное для своего дисплея. Display Tweaks может
переопределять SkyrimPrefs, поэтому исправление только одного INI не всегда
достаточно. Лог подтвердил `Windowed: 1` и окно `2560x1600`.

`LockCursor=false` отключает принудительное удержание курсора этим плагином,
`ForceMinimize=true` сворачивает игру при потере фокуса. **Это настроенные
параметры, не отдельно подтверждённый универсальный фикс Alt+Tab.** При возврате
в уже зависший процесс фокус восстанавливался, но игра не оживала. Если
автосворачивание мешает на вашей системе, верните `ForceMinimize=false`.
Для ENB/ReShade автор конфигурации предупреждает о рисках `ForceMinimize`;
здесь ENB уже был убран.

Увеличение GNOME `check-alive-timeout` с 5000 до 120000 мс уменьшило частоту
диалогов «не отвечает», но **не исправило зависание игры**. Настройка общая для
всех приложений пользователя:

```bash
gsettings set org.gnome.mutter check-alive-timeout 120000
```

Возврат прежнего значения: `gsettings set org.gnome.mutter check-alive-timeout 5000`.

## 7. Исправление производительности: DXVK вместо WineD3D

После исправления зависания игра была работоспособна, но в открытом мире
пользователь наблюдал **20–23 FPS**. Лимит Display Tweaks был 75 FPS: это потолок,
а не объяснение просадки до двадцати кадров.

Поводом для проверки стал [гайд Kraito в Discord](https://discord.com/channels/825185921359413278/1291490176006094850/1524679536329883719)
и следующие сообщения. Автор использует Proton/Proton-GE и предлагает настройки
DLL, FPS и FSR. Наш способ запуска через обычный Wine уже работал и **не был
заменён чужим префиксом или Proton**. Вместо буквального переноса всего гайда
проверили отдельно графический путь.

### Последовательность и подтверждённый результат

1. Убрали подробную трассировку Wine, оставив системный Wine 11.17 и WineD3D.
   Включили встроенный OSD SSE Display Tweaks для FPS, времени кадра и VRAM.
   Пользователь снова сообщил о 20–23 FPS: выключение трассировки само по себе
   проблему не решило.
2. Установили только две x64 DLL из официального **DXVK 3.1**: `d3d11.dll`
   и `dxgi.dll`. Добавили per-EXE overrides для `SkyrimSE.exe`, не заменяя
   системные DLL префикса и не меняя .NET, моды, разрешение или ограничитель FPS.
3. Логи подтвердили DXVK 3.1 на RTX 5080 Laptop GPU, поддержку graphics pipeline
   libraries, создание кеша и использование 24 потоков компилятора.
4. При первой попытке пользователь сообщил о вылете во время загрузки уровня.
   Проверка нашла живой процесс, отсутствие свежего crash dump, событие
   `kPostLoadGame` в логе RFAD и `Window minimized` в Display Tweaks.
   Поэтому падение процесса **не было подтверждено**; точная причина исчезновения
   окна не установлена. Для повторения включили трассировку исключений Wine,
   подробные логи DXVK и запись состояния процесса/GPU.
5. После повторного запуска пользователь подтвердил: **игра работает хорошо,
   ровный фреймрейт 75 FPS**. Это достигнутый целевой результат, а не обещание
   такой производительности на любом ноутбуке или во всех локациях.

Итоговые неизменённые параметры:

```ini
; MO2/profiles/RFAD_SE/Skyrim.ini и SkyrimCustom.ini
[Display]
bLockFrameRate=1

; SSEDisplayTweaks.ini
[Render]
Fullscreen = false
Borderless = true
Resolution = 2560x1600
EnableVSync = true
FramerateLimit = 75
```

**FSR не использовался, ENB не возвращали, `bLockFrameRate=0` не применяли.**
После достижения 75 FPS дополнительный эксперимент с этим параметром не
понадобился. Значения FPS сообщены пользователем; отдельный автоматизированный
benchmark и длительный тест стабильности не проводились. Успешный повторный
запуск был с диагностической трассировкой, поэтому это не формальный замер
накладных расходов каждого компонента.

### Как подключали DXVK, сохраняя рабочий Wine

Перед изменениями RFAD-префикс был остановлен и скопирован с сохранением ссылок
в `$HOME/.local/state/rfad/performance-experiment-UXWEFq0B/prefix-working`.
Там же сохранены исходные профильные INI и конфиг Display Tweaks.

Официальный архив: [DXVK 3.1](https://github.com/doitsujin/dxvk/releases/tag/v3.1).
SHA256 скачанного `dxvk-3.1.tar.gz` совпал с метаданными release asset:

```text
30f9cc326874be344285582275446968cfa4c069db31ce56df312d6644179154
```

После распаковки **x64** `d3d11.dll` и `dxgi.dll` скопировали в корень RFAD
рядом со `SkyrimSE.exe`. В этой установке оба целевых файла перед копированием
отсутствовали. Если у вас там ENB/ReShade или другие DLL, сначала разберитесь с
их назначением и сохраните копии — не перезаписывайте их вслепую.

Overrides только для Skyrim:

```bash
export WINEPREFIX="$HOME/.local/share/wineprefixes/rfad"
wine reg add 'HKCU\Software\Wine\AppDefaults\SkyrimSE.exe\DllOverrides' \
  /v d3d11 /t REG_SZ /d native,builtin /f
wine reg add 'HKCU\Software\Wine\AppDefaults\SkyrimSE.exe\DllOverrides' \
  /v dxgi /t REG_SZ /d native,builtin /f
```

Для лаунчера явно оставили встроенные библиотеки, чтобы новые DLL рядом с EXE
не меняли его графический путь:

```bash
wine reg add 'HKCU\Software\Wine\AppDefaults\rfad-launcher.exe\DllOverrides' \
  /v d3d11 /t REG_SZ /d builtin /f
wine reg add 'HKCU\Software\Wine\AppDefaults\rfad-launcher.exe\DllOverrides' \
  /v dxgi /t REG_SZ /d builtin /f
```

Ранее установленные overrides `d3dx11_43` и `d3dcompiler_43`, native .NET
Framework 4.8, Windows 10 для префикса и Windows 8 только для WebView2 сохранены.
`d3d11.dll` DXVK — не DLL ENB и не Microsoft D3D11, требующая установки Windows.
Это альтернативная реализация D3D11 поверх Vulkan для Wine.

Для проверки использовали `DXVK_HUD=devinfo,fps,frametimes,compiler` и
`DXVK_LOG_PATH` с отдельным каталогом. В логах видны:

```text
DXVK: v3.1
Graphics pipeline libraries supported
DXVK: Using 24 compiler threads
```

DXVK создаёт свой кеш автоматически. Graphics pipeline libraries позволяют
компилировать шейдеры при их загрузке игрой, раньше первого draw call, если это
позволяет поведение игры. **Ручная предкомпиляция через Steam/Fossilize здесь не
применялась.** ENB компилирует собственные эффекты; удаление ENB не означает,
что Skyrim потерял обязательный компилятор своих шейдеров. Из этого опыта также
нельзя выделить точную долю улучшения от кеша и от более эффективного рендерера.

### Что не переносили из гайда

- .NET 6 не подменяет .NET Framework 4.8: в рабочем префиксе сохранены оба.
- Активный Engine Fixes 7.0 загружается из RFAD_PATCH и использует новую схему
  ключей (`bMaxStdIO`, `iSaveGameMaxSize`). Старые `MaxStdio`/`SaveGameMaxSize`
  из гайда и удаление `iSaveGameMaxSize` не применяли.
- Успех автора с ENB под Proton не отменяет проблемы нашей первоначальной
  ENB-конфигурации, но и не позволяет объявлять все ENB несовместимыми с Linux.
- Не возвращали захват курсора или exclusive fullscreen ради ненужного FSR.

### Откат

После закрытия игры убрать **только добавленные DXVK** `d3d11.dll`/`dxgi.dll`
из корня RFAD в отдельный каталог и восстановить четыре изменённых значения
overrides из своих исходных копий. В нашей установке этих четырёх значений
раньше не было, поэтому `stage-B-rollback.reg` удаляет только их. Не удалять
`d3dx9_42.dll` Engine Fixes, .NET, профиль или моды. Полный рабочий префикс
сохранён отдельно для дополнительного восстановления.

## 8. Штатный повторный запуск и полезные журналы

```bash
cd "$HOME/Games/RFAD"
WINEPREFIX="$HOME/.local/share/wineprefixes/rfad" \
  LANG=ru_RU.UTF-8 LC_ALL=ru_RU.UTF-8 WINEDEBUG=-all \
  wine ./rfad-launcher.exe
```

Путь запуска: лаунчер → MO2 → профиль `RFAD_SE` → `SKSE` → `SkyrimSE.exe`.
Не запускайте голый SkyrimSE.exe в обход MO2 при проверке этой мод-сборки.

| Где смотреть | Что даёт |
|---|---|
| `MO2/logs/mo_interface.log` и свежий `usvfs-*.log` | запуск SKSE и работа виртуальной файловой системы |
| `MO2/overwrite/NetScriptFramework/Crash/` | свежие игровые crash-отчёты |
| `MO2/mods/NET Script Framework/NetScriptFramework/NetScriptFramework.log.txt` | загрузка framework и четырёх его плагинов в этой сборке |
| Wine Documents → `My Games/Skyrim Special Edition/SKSE/` | `skse64.log`, Display Tweaks, OpenAnimationReplacer и другие плагины |
| `$HOME/.local/state/rfad/install.log` | результат установки Inno Setup |
| `$HOME/.local/state/rfad/prerequisites/dotnet48-install.log` | установка Microsoft Framework |
| `$HOME/.local/state/rfad/performance-experiment-UXWEFq0B/` | исходные INI, резервный префикс, результаты первого теста и логи DXVK |
| `performance-experiment-UXWEFq0B/stage-B-traced-repro/` | `wine.log`, `SkyrimSE_d3d11.log`, `SkyrimSE_dxgi.log`, `gpu.csv`, `processes.log` повторного диагностического запуска |

Документы Wine могут быть ссылкой на Linux `$HOME/Documents`. Проверяйте
фактический путь и дату журнала. В `MO2/crashDumps` этой сборки лежали старые
дампы MO2/Creation Kit 2023–2026 годов, не относящиеся к текущему зависанию.

Для диагностического запуска можно добавить
`WINEDEBUG='-all,+timestamp,+pid,+seh,+debugstr,+loaddll'` и перенаправить вывод
в файл. После диагностики подробную трассировку лучше выключить: журналы растут.
Не считайте все `fixme`, предупреждения MESA-EGL или обработанные исключения
фатальными без подтверждения исчезновением процесса, crash-отчётом или симптомом.

## Итог и границы проверки

- Обычная установка через Wine завершилась примерно за 12 минут.
- Лаунчер WebView2 отрисовывается и штатно обновляет сборку.
- Native `d3dx11_43` устранил конкретный первоначальный вылет в заглушке Wine.
- Native `d3dcompiler_43` был установлен, но рабочего ENB не получилось.
- Удаление ENB вернуло нормальную картинку.
- Замена Wine Mono на Microsoft .NET Framework 4.8 позволила пройти зависание
  стартовой сцены при активации первого квеста — подтверждено пользователем.
- Подключение DXVK 3.1 к тому же Wine-префиксу исправило низкую производительность
  в открытом мире: пользователь подтвердил ровные 75 FPS вместо 20–23 FPS
  при 2560×1600, без FSR/ENB и без изменения `bLockFrameRate`.
- Длительная стабильность, все квесты, ENB под другим раннером и универсальное
  исправление Alt+Tab **не проверены**.

## Первичные источники

- [DXVK: документация](https://github.com/doitsujin/dxvk) — D3D11/DXGI, HUD, кеш и graphics pipeline libraries.
- [DXVK 3.1: официальный релиз](https://github.com/doitsujin/dxvk/releases/tag/v3.1) — проверенная версия DLL.
- [Wine 11.17: спецификация d3dx11_43](https://github.com/wine-mirror/wine/blob/wine-11.17/dlls/d3dx11_43/d3dx11_43.spec) — функция загрузки текстуры объявлена заглушкой.
- [Wine 11.17: HLSL codegen](https://github.com/wine-mirror/wine/blob/wine-11.17/libs/vkd3d/libs/vkd3d-shader/hlsl_codegen.c) — источник ошибки flattening conditional blocks.
- [Wine Mono](https://github.com/wine-mono/wine-mono) — назначение как замены .NET Framework и возможность сосуществования с .NET 5+.
- [Microsoft .NET Framework 4.8](https://dotnet.microsoft.com/en-us/download/dotnet-framework/net48) — официальный runtime.
- [ENB для Skyrim SE](https://enbdev.com/download_mod_tesskyrimse.html) — отличие x64 SE от старого Skyrim в части менеджера памяти.
- [NetScriptFramework: документация автора](https://www.nexusmods.com/skyrimspecialedition/mods/21294?tab=docs) — расположение логов и DLL загрузчика.
- [GNOME Mutter: параметры](https://github.com/GNOME/mutter/blob/main/data/org.gnome.mutter.gschema.xml.in) — смысл `check-alive-timeout`.
