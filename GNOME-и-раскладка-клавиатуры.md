# GNOME и раскладка клавиатуры

## Переключение Left Alt + Left Shift

GNOME обычно назначает переключение источника ввода на `Super+Space`. Для
привычного сочетания Windows используйте системную XKB-опцию
`grp:lalt_lshift_toggle`: она означает именно левый Alt вместе с левым Shift и
работает на уровне сеанса GNOME, а не отдельного приложения.

Проверьте порядок раскладок и текущие XKB-опции:

```bash
gsettings get org.gnome.desktop.input-sources sources
gsettings get org.gnome.desktop.input-sources xkb-options
```

Для раскладок US и RU настройка выглядит так:

```bash
gsettings set org.gnome.desktop.input-sources sources "[('xkb', 'us'), ('xkb', 'ru')]"
gsettings set org.gnome.desktop.input-sources xkb-options "['grp:lalt_lshift_toggle']"
```

Вторая команда заменяет весь список `xkb-options`. Если там уже есть нужные
опции Compose, Caps Lock или цифровой клавиатуры, добавьте
`'grp:lalt_lshift_toggle'` к существующему списку, а не стирайте его.

Настройка применяется сразу. Перелогин не требуется, но после следующего входа
она также сохраняется. Штатные `Super+Space` и `Shift+Super+Space` остаются
доступны параллельно.

Проверка точного результата:

```bash
gsettings get org.gnome.desktop.input-sources xkb-options
# ['grp:lalt_lshift_toggle']
```

В проверенной конфигурации GNOME под Wayland источники имеют порядок `us`, `ru`,
а переключение выполняется `Left Alt + Left Shift`.

## Откат

Чтобы вернуть стандартные XKB-опции GNOME:

```bash
gsettings reset org.gnome.desktop.input-sources xkb-options
```

Команда сбрасывает весь список. Если до изменения были другие пользовательские
XKB-опции, безопаснее вернуть заранее сохранённое значение через `gsettings set`.
