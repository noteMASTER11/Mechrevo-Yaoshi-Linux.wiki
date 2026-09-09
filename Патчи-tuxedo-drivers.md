# Патчи tuxedo-drivers

Upstream фиксирован на `tuxedo-drivers v4.22.3`, commit
`0b2f8c6ab7ef709343ae74b3de51dcae45357641`.

## Предусловия

- Точная конфигурация подтверждена.
- Активное ядро и headers: `7.2.3-1-cachyos`.
- Не установлены конкурирующие `tuxedo-drivers-dkms` или
  `tuxedo-drivers-mechrevo-dkms`.
- Есть резервная загрузка.

## Что меняют два патча

[0001-exact-mechrevo-profile.patch](https://github.com/noteMASTER11/Mechrevo-Yaoshi-Linux/blob/main/patches/tuxedo-drivers/4.22.3/0001-exact-mechrevo-profile.patch)
добавляет точный DMI-профиль, выбирает ветки Uniwill/TUXI/ITE и ограничивает
NVIDIA power driver конкретным GPU/subsystem. По умолчанию его `active_mode=0`.

[0002-linux-7-rgb-max-intensity.patch](https://github.com/noteMASTER11/Mechrevo-Yaoshi-Linux/blob/main/patches/tuxedo-drivers/4.22.3/0002-linux-7-rgb-max-intensity.patch)
задаёт `max_intensity=0xff` для шести инициализаторов RGB-каналов на Linux 7.2+.

## Команды

Соберите всё без установки:

```bash
./scripts/build-packages.sh
pacman -Qp dist/tuxedo-drivers-mechrevo-cachyos-4.22.3-3-x86_64.pkg.tar.zst
```

Перед установкой ещё раз проверьте профиль и пакет:

```bash
./scripts/audit-hardware.sh
sudo pacman -U dist/tuxedo-drivers-mechrevo-cachyos-4.22.3-3-x86_64.pkg.tar.zst
sudo depmod -a 7.2.3-1-cachyos
sudo mkinitcpio -P
sudo reboot
```

После загрузки:

```bash
for m in tuxedo_keyboard ite_8291 tuxedo_io tuxedo_nb02_nvidia_power_ctrl; do
  modinfo -n "$m"
done
lsmod | grep -E 'tuxedo|uniwill|ite_8291'
```

## Ожидаемый результат

Все перечисленные модули находятся в
`/lib/modules/7.2.3-1-cachyos/updates/mtp/`. Загружены `tuxedo_keyboard`,
`ite_8291`, `tuxedo_io` и диагностический NVIDIA power module. Установка пакета
не включает EC writes автоматически.

## Если не сработало

- `invalid module format` — пакет собран не для активного ядра.
- `No such device` — профиль не совпал либо нужный WMI/USB interface отсутствует.
- Ошибка `git apply` — upstream уже другой; патч надо переносить и проверять,
  а не применять с `--reject`.
- Secure Boot rejection виден в `journalctl -b -k`.

## Откат

Загрузите резервное ядро, затем:

```bash
sudo pacman -Rns tuxedo-drivers-mechrevo-cachyos
sudo depmod -a
sudo mkinitcpio -P
```

Полный вариант: [[Откат и устранение неполадок]].
