# TUXEDO Control Center

TCC состоит из Electron GUI и службы `tccd`. Аппаратные профили, вентиляторы,
CPU и подсветка работают через драйверы предыдущего раздела.

## Предусловия

- `tuxedo-drivers-mechrevo-cachyos 4.22.3-3` установлен и загружен.
- Node.js не старше минимальной линии пакета (`nodejs>=24`).
- `uccd.service` остановлен и не включён: два EC daemon одновременно запрещены.
- Исходник закреплён на TCC `v3.0.9`, commit
  `1a4d39ba5795e08e4e1ff6245ac908e2712262bf`.

## Патчи

[0001-exact-device-alias.patch](https://github.com/noteMASTER11/Mechrevo-Yaoshi-Linux/blob/main/patches/tuxedo-control-center/3.0.9/0001-exact-device-alias.patch)
читает `board_version` и сопоставляет четыре точных поля с
`STELLARIS16I07`. Другие устройства не затрагиваются.

[0002-epp-validation-loop.patch](https://github.com/noteMASTER11/Mechrevo-Yaoshi-Linux/blob/main/patches/tuxedo-control-center/3.0.9/0002-epp-validation-loop.patch)
описан отдельно в [[Профили CPU и EPP]].

[0003-aquaris-autoconnect.patch](https://github.com/noteMASTER11/Mechrevo-Yaoshi-Linux/blob/main/patches/tuxedo-control-center/3.0.9/0003-aquaris-autoconnect.patch)
добавляет безопасное автоматическое подключение водяного охлаждения Aquaris при
запуске TCC.

## Команды

```bash
./scripts/build-packages.sh
pacman -Qp dist/tuxedo-control-center-mechrevo-3.0.9-9-x86_64.pkg.tar.zst

systemctl is-active uccd.service || true
sudo pacman -U dist/tuxedo-control-center-mechrevo-3.0.9-9-x86_64.pkg.tar.zst
sudo systemctl daemon-reload
sudo systemctl enable --now tccd.service
```

Проверка:

```bash
systemctl status --no-pager tccd.service
journalctl -b -u tccd.service --no-pager
busctl --system list | grep -i tuxedo
tuxedo-control-center
```

## Автоподключение водянки Aquaris

Штатный TCC умеет управлять `CoolingSystem LCT21001/LCT22002`, но после нового
входа в GNOME не восстанавливает BLE-соединение сам. Патч `0003` запускает поиск
после инициализации `tccd` и tray, находит ранее сохранённую водянку и применяет
последние параметры подсветки, вентилятора и помпы.

Алгоритм намеренно консервативный:

- без ранее сохранённого устройства автоматическое подключение не выполняется;
- сначала проверяется точный Bluetooth-адрес;
- если случайный BLE-адрес изменился, допускается только одно точное совпадение
  сохранённого имени модели;
- для старой конфигурации без имени разрешена однократная миграция лишь при
  корректном MAC-адресе и единственной видимой поддерживаемой водянке;
- поиск и подключение повторяются при временной ошибке, но discovery всегда
  останавливается;
- ручные Connect/Disconnect отменяют фоновый поиск и выполняются с ним
  последовательно;
- операции записи и разрыва соединения ограничены тайм-аутами, а неуспешное
  восстановление состояния не выдаётся за успешное подключение.

Последнее устройство и его состояние находятся в `~/.tcc/user.conf` в полях
`aquarisSaveState` и `aquarisLastDeviceName`. Не публикуйте файл целиком без
просмотра: это пользовательская конфигурация.

### Проверка без выключения Bluetooth

Сначала убедитесь, что состояние водянки сохранено через кнопку Save в TCC.
Затем можно разорвать соединение только с ней и перезапустить tray:

```bash
bluetoothctl devices | grep 'CoolingSystem LCT'
bluetoothctl disconnect AA:BB:CC:DD:EE:FF   # подставить свой адрес
pkill -f '^/opt/tuxedo-control-center/tuxedo-control-center( |$)'
/opt/tuxedo-control-center/tuxedo-control-center --tray &
sleep 10
bluetoothctl info AA:BB:CC:DD:EE:FF | grep -E 'Connected|Name'
bluetoothctl show | grep Discovering
```

Ожидается `Connected: yes` и `Discovering: no`. Проверенный экземпляр
`LCT22002` дополнительно ответил по Nordic UART: `MCU F/W Version: 2.0.0.4`.
Это подтверждает не только флаг BlueZ, но и рабочий GATT-канал управления.

Если адрес водянки изменился, снова найдите его через `bluetoothctl devices`.
Не выключайте Bluetooth целиком для диагностики: так теряется различие между
ошибкой адаптера и ошибкой подключения конкретного устройства.

## Ожидаемый результат

`tccd.service` активен, в описании службы указан профиль
`runtime-mechrevo-yaoshi-x6ar55xy-intel`, GUI открывается и определяет устройство
как совместимую ветку Stellaris 16 Gen 7. `uccd` не активен. При сохранённой
Aquaris водянка подключается автоматически, а фоновое сканирование завершается.

## Если не сработало

- `tccd` сразу завершается — проверьте `journalctl`, Node major и native addon.
- GUI есть, аппаратных функций нет — проверьте `tuxedo_io` и точный DMI alias.
- Постоянно меняется профиль — смотрите [[Профили CPU и EPP]].
- Aquaris видна, но не подключается — проверьте сохранённый UUID/имя в
  `~/.tcc/user.conf`, `bluetoothctl info` и журнал процесса TCC.
- Не удаляйте случайно весь каталог настроек: сначала переименуйте его и
  сравните поведение.

## Откат

```bash
sudo systemctl disable --now tccd.service
sudo pacman -Rns tuxedo-control-center-mechrevo
```

При необходимости верните штатный пакет TCC только вместе с совместимой версией
его драйверов.
