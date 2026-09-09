# NVIDIA RTX 5080 Laptop и TGP

Для этой точной конфигурации зафиксированы GPU `10de:2c19`, subsystem
`1d05:6041`, vBIOS `98.03.5E.00.5C` и OEM-потолок 175 Вт. 175 Вт — верхняя
граница, а не обещание постоянного потребления.

## Предусловия

- Питание от штатного блока; ноутбук стоит на твёрдой открытой поверхности.
- Установлены одной версии `linux-cachyos-nvidia-open` и `nvidia-utils`.
- Активен `nvidia-powerd.service`; нет `.run`-драйвера и смешанных версий.
- Перед `active_mode=1` пройден точный аудит и проверены датчики/вентиляторы.

## Безопасный режим по умолчанию

Патч загружает `tuxedo_nb02_nvidia_power_ctrl` с `active_mode=0`.
Так можно проверить совпадение, не включая запись лимита в EC.

## Команды

Сначала только чтение:

```bash
./scripts/audit-hardware.sh
modinfo -F version nvidia
nvidia-smi --query-gpu=name,driver_version,vbios_version,power.max_limit --format=csv
systemctl is-active nvidia-powerd.service
sudo cat /sys/module/tuxedo_nb02_nvidia_power_ctrl/parameters/active_mode
```

Если все предусловия совпали, включите режим примером из пакета:

```bash
sudo install -Dm644 \
  /usr/share/doc/tuxedo-drivers-mechrevo-cachyos/tuxedo-nvidia-power-active.conf.example \
  /etc/modprobe.d/tuxedo-nvidia-power-active.conf
sudo mkinitcpio -P
sudo reboot
```

После загрузки:

```bash
sudo cat /sys/module/tuxedo_nb02_nvidia_power_ctrl/parameters/active_mode
journalctl -b -k --no-pager | grep -Ei 'tuxedo.*nvidia|nvidia.*power|xid'
nvidia-smi --query-gpu=power.draw,power.limit,power.max_limit,temperature.gpu --format=csv -l 2
```

Последняя команда только наблюдает; остановите её `Ctrl+C`. Новый
стресс-тест проект не запускает.

## Ожидаемый результат

Версии kernel module и userspace совпадают (`610.57.04` в проверенном
снимке), лицензия модуля содержит `MIT/GPL`, `nvidia-powerd` активен. После
явного включения `active_mode` равен `1`/`Y`; OEM-потолок остаётся 175 Вт.

## Если не сработало

- API mismatch — переустановите согласованную пару `linux-cachyos-nvidia-open`/
  `nvidia-utils` и перезагрузитесь.
- Xid, чёрный экран, нестабильность, нештатные температуры или вентиляторы —
  немедленно отключите active mode.
- Не достигать 175 Вт в лёгкой или CPU-bound нагрузке нормально.

## Откат

Удалите только созданную настройку, пересоберите initramfs и перезагрузитесь:

```bash
sudo rm /etc/modprobe.d/tuxedo-nvidia-power-active.conf
sudo mkinitcpio -P
sudo reboot
```

После загрузки `active_mode` должен вернуться в `0`/`N`.
