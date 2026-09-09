# RGB-клавиатура

В ноутбуке используется ITE `048d:600b` с per-key RGB. После загрузки драйвера
создаётся 126 устройств `rgb:kbd_backlight_*`.

## Предусловия

- Загружен модуль `ite_8291` из пакета проекта.
- Применён `0002-linux-7-rgb-max-intensity.patch`.
- TCC и `tccd` одной версии, без конкурирующего RGB/EC daemon.

## Команды

```bash
modinfo -n ite_8291
find /sys/class/leds -maxdepth 1 -name 'rgb:kbd_backlight*' | wc -l

first_led=$(find /sys/class/leds -maxdepth 1 -name 'rgb:kbd_backlight*' | sort | head -n1)
printf 'device=%s\n' "$first_led"
cat "$first_led/max_brightness"
cat "$first_led/multi_index" 2>/dev/null || true
cat "$first_led/multi_intensity" 2>/dev/null || true
```

Изменяйте цвет через TCC. Прямая запись во все 126 sysfs-файлов не нужна и
может конфликтовать с `tccd`.

## Ожидаемый результат

Счётчик равен 126, `multi_index` описывает каналы RGB, а TCC меняет цвет и
яркость без исчезновения устройств и ошибок `ite_8291` в kernel journal.

## Если не сработало

```bash
journalctl -b -k | grep -Ei 'ite_8291|led|rgb'
pacman -Qo "$(modinfo -n ite_8291)"
```

- Ноль устройств — не загружен правильный модуль или не совпал контроллер.
- Устройства есть, цвет чёрный/не меняется — проверьте наличие шести строк
  `.max_intensity = 0xff` в применённом патче.
- После сна состояние теряется — сначала проверьте [[Сон гибернация и питание]].

## Откат

Откат RGB-патча требует пересборки всего driver package без 0002 и перезагрузки.
Не выгружайте `ite_8291` во время работы TCC; безопаснее загрузить резервное ядро
и удалить пакет проекта по инструкции [[Откат и устранение неполадок]].
