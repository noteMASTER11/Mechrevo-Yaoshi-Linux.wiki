# LightBar: исходники SREP и воспроизведение исследования

Обзор: [[LightBar исследование]]. По просьбе владельца в репозитории размещён
**только минимальный исходный набор для SREP**, без BIOS/EC и артефактов.

[Каталог research/lightbar/srep](https://github.com/noteMASTER11/Mechrevo-Yaoshi-Linux/tree/main/research/lightbar/srep)
содержит R5, read-only Audit A1, startup/config, host-тесты, базовые build/test
scripts и подробный README. Установка Linux-драйверов не меняется; raw EC-write
helpers и новые DKMS-пакеты из исследования сюда не включены.

## Получение и безопасная сборка

```bash
git clone https://github.com/noteMASTER11/Mechrevo-Yaoshi-Linux.git
cd Mechrevo-Yaoshi-Linux
mkdir -p research/lightbar/srep/deps
git clone https://github.com/tianocore/edk2.git research/lightbar/srep/deps/edk2
git -C research/lightbar/srep/deps/edk2 checkout --detach 6abc1c06585ffd66d23a74811a930d8d0f88cef7
git clone https://github.com/Maxinator500/SmokelessRuntimeEFIPatcher-RUS.git research/lightbar/srep/deps/srep-rus
git -C research/lightbar/srep/deps/srep-rus checkout --detach e604702bac89fc03f01360ed0b15db23d1c011b5
bash research/lightbar/srep/build.sh research/lightbar/srep/deps/edk2
bash research/lightbar/srep/test.sh research/lightbar/srep/deps/edk2
```

Нужны Git, Bash, Clang, lld-link, Python 3 и coreutils. Helpers используют
только заголовки EDK2; эти команды не собирают и не запускают сам SREP.
Получение SREP **0.2.4**, отдельного UEFI Shell, раскладка существующей FAT32
флешки, единственный `.cfg`, ограничения Secure Boot, ручной `exit` и откат —
в [README набора](https://github.com/noteMASTER11/Mechrevo-Yaoshi-Linux/blob/main/research/lightbar/srep/README.md).
Автоматического форматирования, установки, запуска EFI или повышения привилегий нет.

Опциональные R5 host-тесты требуют **собственного исходного HII package list**;
он не распространяется. Путь передаётся вторым аргументом `test.sh`. Полный
BIOS, уже patched HII и полученный offline-result не следует использовать
в качестве firmware update. По умолчанию отсутствие fixture явно отмечается
как пропуск только этих R5 проверок; synthetic A1/startup/build тесты выполняются.

## Откуда брались инструменты и сведения

| Назначение | Upstream и исследованный commit |
|---|---|
| Runtime EFI patcher | [Maxinator500/SmokelessRuntimeEFIPatcher-RUS](https://github.com/Maxinator500/SmokelessRuntimeEFIPatcher-RUS/tree/e604702bac89fc03f01360ed0b15db23d1c011b5) — `e604702b…` |
| EFI headers / Shell source | [tianocore/edk2](https://github.com/tianocore/edk2/tree/6abc1c06585ffd66d23a74811a930d8d0f88cef7) — `6abc1c06…` |
| Firmware volumes / PE extraction | [LongSoft/UEFITool](https://github.com/LongSoft/UEFITool/tree/dac91b26733ca21cb204e41614c1b8c81cc50860) — `dac91b26…` |
| IFR extraction | [LongSoft/IFRExtractor-RS](https://github.com/LongSoft/IFRExtractor-RS/tree/b1b9b36c00e3209ff0b1d2a76f10cb17e339473d) — `b1b9b36c…` |
| AMI package analysis | [platomav/BIOSUtilities](https://github.com/platomav/BIOSUtilities/tree/70c3a0852a6aa2643c8114ea73bc833e3b4cff0d) — `70c3a085…` |
| Linux Uniwill/ITE paths | [tuxedocomputers/tuxedo-drivers](https://github.com/tuxedocomputers/tuxedo-drivers/tree/0b2f8c6ab7ef709343ae74b3de51dcae45357641), версия 4.22.3 |
| EC field descriptions | [Wer-Wolf/uniwill-laptop](https://github.com/Wer-Wolf/uniwill-laptop/tree/5a24248f6422a0b673a47cbfd65e19a98eb4c8a9) |
| Userspace/sysfs reference | [nanomatters/ucc](https://github.com/nanomatters/ucc/tree/d2987af6cbaa39a7357dc610d107da269d42b3a0) |

Для офлайн-повторения анализа BIOS эти проекты клонируются отдельно; сборка —
по README закреплённой версии, входы — собственные законно полученные образы.
Сначала извлекается реальный capsule/BIOS payload, затем модули по GUID,
IFR/strings, executable sections и переменные. Совпадение имени строки или
одного GUID не является семантическим сравнением всей прошивки.
Версии использованных BIOS/EC перечислены в [[LightBar BIOS EC и NVRAM]].

## Что оставлено только локально

Полные BIOS/EC/SPI/NVRAM, извлечённые OEM PE/DLL, Control Center, декомпиляции,
USB/kernel/EFI журналы, HII before/after, фотографии, готовые `.efi/.ko`,
пакеты и сторонние toolchain-клоны не загружены. Не публикуется и сырой
диалог/история shell: в них могут находиться пароли, идентификаторы и пути.
Wiki заменяет архив текстовым изложением результатов, а не обещает побайтную
воспроизводимость без исходных входов владельца.

Собственные источники — MIT проекта. Для EDK2/SREP/Linux/upstream действуют
их собственные условия; лицензия проекта не перелицензирует чужие firmware
или исходники. Сторонние бинарники нужно получать у авторов, не из этого репозитория.

## Остановка и продолжение

Программные попытки света/цвета/reset и обследование до ОС описаны полностью,
включая отрицательные результаты. Дальнейшие слепые EC/GPIO/NVRAM-записи и
прошивка неидентифицированного MCU не обоснованы. Нет необходимости повторять
уже не помогшее снятие AC/аккумулятора как якобы новый тест.

Для продолжения нужен различающий факт: топология исправного X6AR55 с тем же
баром, читаемая маркировка MCU/схема, измеренное питание/reset/USB на дочерней
плате. Подключения внутри включённого ноутбука и замыкание неизвестных пинов
не являются допустимой заменой такой диагностики. Пока таких данных нет,
правильный статус — **причина не установлена, LightBar не восстановлен**.
