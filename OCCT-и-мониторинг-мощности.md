# OCCT: GPU и мониторинг мощности

На проверенной конфигурации используется нативная Linux-версия OCCT 17.1 из
Steam. Сам стресс-тест запускается, но стандартный запуск из Steam имеет две
отдельные проблемы:

1. интерфейс не показывает RTX 5080 Laptop и её датчики;
2. без привилегированного доступа OCCT не создаёт датчики мощности CPU.

Ни изменение выбранного GPU в `OCCT.config.json`, ни ручное добавление имён
сенсоров не исправляют отсутствие источника данных. Сначала OCCT должен увидеть
устройство и получить доступ к аппаратным счётчикам.

## Почему пропадает GPU

Steam запускает нативный ELF-файл `OCCTGUI` внутри Steam Linux Runtime
(Pressure Vessel, профиль `sniper`). В этом окружении библиотека NVML может
загружаться и даже читать видеокарту, но GUI OCCT 17.1 не формирует GPU-раздел.
Тот же `OCCTGUI`, запущенный непосредственно в основной системе, сразу показывает
RTX 5080 Laptop, её температуру, загрузку, память, текущую мощность и предел
мощности.

Поэтому для OCCT создан отдельный пункт приложений:

```text
OCCT (нативно, с датчиками GPU)
```

Он не использует кнопку **Play** в Steam. Распакованные ресурсы хранятся в
`~/.local/lib/occt-native/`; эта копия занимает около 416 МиБ. Пользовательский
launcher находится в `~/.local/bin/occt-native`, а desktop-файл — в
`~/.local/share/applications/occt-native.desktop`.

## Почему нет ваттов CPU

На Linux 7.2 счётчики Intel RAPL доступны, но `/dev/cpu/*/msr` защищены не только
правами файла. Ядро дополнительно требует capability `CAP_SYS_RAWIO`. Поэтому
`chmod` для MSR сам по себе не помогает: открытие устройства всё равно отвечает
`EPERM`.

При доступе к MSR библиотека OCCT создаёт следующие датчики Core Ultra 9 275HX:

- `Cores Power`;
- `Platform Power`;
- `CPU Graphics Power`;
- `Package Power` — основной показатель мощности всего CPU package;
- `DRAM Power`.

Проверка сырого RAPL-счётчика показала около 8,9 Вт в простое. API OCCT в том же
режиме показал `Package Power` около 8,5 Вт. Нулевые `Platform Power`,
`CPU Graphics Power` или `DRAM Power` допустимы, если конкретный домен не
используется либо процессор не публикует для него отдельное значение.

## Безопасная схема запуска

Весь интерфейс OCCT не запускается от root. Вместо этого ярлык вызывает через
`pkexec` фиксированный root-owned helper:

```text
ярлык пользователя
  → pkexec /usr/local/libexec/occt-native-with-rawio
  → setpriv: UID/GID снова user, только CAP_SYS_RAWIO
  → нативный OCCTGUI
```

Helper принадлежит `root:root` и имеет режим `0755`. Он принимает только заранее
заданные пути OCCT, сбрасывает окружение Steam Runtime, возвращает процессу UID и
группы вошедшего пользователя и добавляет только `CAP_SYS_RAWIO`. Благодаря
этому OCCT использует обычный пользовательский конфиг и подключается к текущему
GNOME/Wayland-сеансу, но может читать MSR.

При каждом запуске ярлыка появляется системный запрос авторизации. Не следует
заменять эту схему на `chmod 666 /dev/cpu/*/msr`, запускать весь GUI как root или
назначать capability пользовательскому изменяемому бинарнику навсегда:
`CAP_SYS_RAWIO` предоставляет чувствительный низкоуровневый доступ к оборудованию.

## Выбранные датчики

В `~/.local/share/Steam/steamapps/common/OCCT/OCCT.config.json` для графиков
добавлены пять CPU power-сенсоров, а также:

- `GPU Power`;
- `GPU Power Limit`;
- `GPU Temperature`;
- `GPU Usage`;
- `Memory Usage` и `Memory Usage %`.

Единственная видеокарта имеет индекс `0`, поэтому
`SelectedMonitoringSummaryGpuIndex` также должен быть равен `0`.

## Проверка

После запуска через новый пункт меню:

```bash
pid="$(pgrep -n OCCTGUI)"
getpcaps "$pid"
grep -E '^(Uid|Gid|CapEff|CapAmb):' "/proc/$pid/status"
grep -E 'OCCTMonitoring|nvidia-ml' "/proc/$pid/maps"
```

Ожидается:

- UID и GID равны UID/GID обычного пользователя;
- `getpcaps` содержит `cap_sys_rawio=eip`;
- загружены полный `OcctMonitoringLib.so` и системный `libnvidia-ml.so`;
- в OCCT присутствуют `Package Power`, `GPU Power` и `GPU Power Limit`.

Сообщения `ipmi-sensors: not found`, `ipmitool: not found` и `zpool: not found`
не относятся к CPU/GPU: это необязательные источники серверной и ZFS-телеметрии.

## После обновления OCCT

Steam может заменить основной бинарник, но постоянная нативная копия ресурсов
сама не обновится. После обновления один раз запустите OCCT из Steam, дождитесь
распаковки `/tmp/OCCT/Resources`, закройте контейнерный экземпляр и обновите
`~/.local/lib/occt-native/Resources`. После копирования повторите проверку выше.

См. также [[NVIDIA RTX 5080 и TGP]] — настройка драйвера, Dynamic Boost и
проверка предела 175 Вт.
