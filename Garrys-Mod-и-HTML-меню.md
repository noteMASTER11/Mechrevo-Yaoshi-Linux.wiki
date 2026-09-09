# Garry's Mod и HTML-меню в Linux

Эта проблема не связана с драйверами ноутбука, но воспроизводилась на описанной
в Wiki установке CachyOS. Игра запускалась, однако вместо главного меню показывала
сообщение о том, что игровые файлы или HTML-движок не удалось загрузить.

## Симптом и точная диагностика

В консоли присутствовала строка:

```text
Attempting to load Chromium...
```

Файлы CEF (`libcef.so`, `html_chromium_client.so` и `chromium_process`) находились
на месте. Запускались процессы `zygote`, `gpu-process` и `utility`, но не появлялся
ни один процесс Chromium с аргументом `--type=renderer`. Поэтому HTML-документ
главного меню не начинал загрузку, а через несколько секунд GMod показывал
резервный экран ошибки.

Проверка процессов:

```bash
ps -eo pid,args | awk '/[c]hromium_process .*--type=renderer/'
```

Пустой результат при открытом проблемном меню подтверждает этот частный случай.
Отключение Workshop-аддонов через `-noworkshop` его не исправило.

## Причина

В ветке GMod `x86-64` для Linux поставляется CEF 86, который может падать при
загрузке. [Facepunch Wiki](https://wiki.facepunch.com/gmod/HTML_Web_Engine)
для этой конфигурации прямо указывает на необходимость GModPatchTool. Это
сторонняя утилита с открытым исходным кодом; она обновляет встроенный CEF до 137
и исправляет связанные с ним файлы меню.

## Исправление

1. В Steam открыть **Garry's Mod → Свойства → Бета-версии** и выбрать ветку
   `x86-64`.
2. Полностью закрыть GMod.
3. Скачать Linux-сборку только со страницы
   [GModPatchTool Releases](https://github.com/solsticegamestudios/GModPatchTool/releases/latest),
   распаковать её и проверить опубликованную контрольную сумму:

   ```bash
   sha256sum -c SHA256SUMS.txt
   ```

4. Разрешить запуск файла и применить патч. Для обычной native-установки Steam:

   ```bash
   chmod +x gmodpatchtool
   ./gmodpatchtool \
     --steam-path "$HOME/.local/share/Steam" \
     --no-sourcescheme
   ```

   `--no-sourcescheme` не обязателен. Здесь он использован, чтобы не менять тему
   старого VGUI вместе с исправлением HTML-движка. Для Flatpak или другой Steam
   Library путь будет отличаться; аргумент должен указывать на каталог установки
   Steam, а не непосредственно на библиотеку `steamapps`.

5. Если на современной glibc renderer всё ещё не запускается, добавить в Steam
   в **Свойства → Параметры запуска**:

   ```text
   GLIBC_TUNABLES=glibc.rtld.optional_static_tls=1024 %command%
   ```

   На проверенной системе этот параметр использовался вместе с обновлённым CEF.

## Проверка результата

После запуска GMod команда диагностики должна показать хотя бы один renderer.
В проверенном запуске устойчиво работали два процесса, а их аргументы содержали:

```text
chromium_process --type=renderer
Chrome/137.0.0.0
```

Главное меню после этого загрузилось полностью. Проверенный снимок:

| Компонент | Значение |
|---|---|
| система | CachyOS, glibc 2.44 |
| графика | NVIDIA open 610.57.04 |
| ветка GMod | `x86-64` |
| build ID GMod | `25213221` |
| GModPatchTool | `20260722` |
| итоговый CEF | Chromium 137 |

Предупреждения локали и ошибки отдельных Workshop-аддонов могут оставаться в
`console.log`; они не означают отказ CEF, если renderer-процесс жив и меню
отображается.

## После обновлений и проверка файлов Steam

GModPatchTool изменяет файлы внутри каталога игры. Обновление GMod или команда
Steam **«Проверить целостность файлов»** может вернуть штатный CEF и снова сломать
меню. В этом случае закройте игру и повторно запустите актуальную версию
GModPatchTool. И наоборот, проверка целостности файлов служит простым способом
вернуть оригинальные файлы, если потребуется откатить патч.

## Источники

- [Facepunch Wiki: Chromium Web Renderer](https://wiki.facepunch.com/gmod/HTML_Web_Engine);
- [исходный код и описание GModPatchTool](https://github.com/solsticegamestudios/GModPatchTool);
- [последний выпуск GModPatchTool](https://github.com/solsticegamestudios/GModPatchTool/releases/latest).
