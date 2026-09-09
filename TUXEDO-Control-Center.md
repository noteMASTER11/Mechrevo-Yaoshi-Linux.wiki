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

## Команды

```bash
./scripts/build-packages.sh
pacman -Qp dist/tuxedo-control-center-mechrevo-3.0.9-4-x86_64.pkg.tar.zst

systemctl is-active uccd.service || true
sudo pacman -U dist/tuxedo-control-center-mechrevo-3.0.9-4-x86_64.pkg.tar.zst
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

## Ожидаемый результат

`tccd.service` активен, в описании службы указан профиль
`runtime-mechrevo-yaoshi-x6ar55xy-intel`, GUI открывается и определяет устройство
как совместимую ветку Stellaris 16 Gen 7. `uccd` не активен.

## Если не сработало

- `tccd` сразу завершается — проверьте `journalctl`, Node major и native addon.
- GUI есть, аппаратных функций нет — проверьте `tuxedo_io` и точный DMI alias.
- Постоянно меняется профиль — смотрите [[Профили CPU и EPP]].
- Не удаляйте случайно весь каталог настроек: сначала переименуйте его и
  сравните поведение.

## Откат

```bash
sudo systemctl disable --now tccd.service
sudo pacman -Rns tuxedo-control-center-mechrevo
```

При необходимости верните штатный пакет TCC только вместе с совместимой версией
его драйверов.
