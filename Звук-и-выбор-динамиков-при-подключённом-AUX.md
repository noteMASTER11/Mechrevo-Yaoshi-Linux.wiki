# Звук и выбор динамиков при подключённом AUX

На проверенном MECHREVO YAOSHI X6AR55xY встроенные динамики и 3,5-мм выход
обслуживает один кодек Realtek ALC274. По умолчанию после подключения AUX
PipeWire автоматически выбирает `Headphones`, а GNOME перестаёт предлагать
`Speakers`. Эта страница сохраняет оба варианта для ручного выбора.

## Проверенный снимок

- ноутбук: MECHREVO YAOSHI Series-X6AR55xY;
- кодек: Realtek ALC274, subsystem `1d05:300f`;
- ядро: `7.2.4-3-cachyos`;
- PipeWire: `1.6.8`;
- WirePlumber: `0.5.17`;
- проверено 15.09.2026 с подключённой по AUX колонкой.

Решение ниже не создаёт второй аппаратный sink. Оно оставляет доступными два
порта одного analog-stereo sink и позволяет выбирать, какой физический выход
использовать.

## Симптом и причина

Найдите встроенную карту и текущий выход:

```bash
pactl info | grep -E 'Server Name|Server Version|Default Sink'
wpctl status
pactl list cards
amixer -c 1 sget 'Auto-Mute Mode'
amixer -c 1 sget Headphone
amixer -c 1 sget Speaker
```

В исходном состоянии при вставленном штекере карта показывала:

```text
analog-output-speaker: Speakers (..., not available)
analog-output-headphones: Headphones (..., availability unknown)
Active Port: analog-output-headphones
```

`Auto-Mute Mode` уже был `Disabled`, поэтому одно только отключение ALSA
auto-mute проблему не решало. Причина находилась в ACP mixer path
`analog-output-speaker.conf`: секция `[Jack Headphone]` объявляла speaker port
недоступным, когда headphone jack подключён.

Номер карты `1` относится только к проверенному снимку. Если он отличается,
найдите ALC274 командой `aplay -l` и подставьте актуальный номер в `amixer -c`.

## Постоянное пользовательское исправление

Не редактируйте файл в `/usr/share`: его перезапишет обновление пакета.
PipeWire поддерживает индивидуальные ACP overrides в
`~/.config/alsa-card-profile`.

Скопируйте системный mixer path в пользовательский каталог:

```bash
install -Dm644 \
  /usr/share/alsa-card-profile/mixer/paths/analog-output-speaker.conf \
  "$HOME/.config/alsa-card-profile/paths/analog-output-speaker.conf"
```

Измените только реакцию speaker port на основной разъём `Headphone`:

```bash
sed -i \
  '/^\[Jack Headphone\]$/,/^\[Jack Dock Headphone\]$/s/^state\.plugged = no$/state.plugged = unknown/' \
  "$HOME/.config/alsa-card-profile/paths/analog-output-speaker.conf"
```

Проверьте получившуюся секцию:

```bash
sed -n \
  '/^\[Jack Headphone\]$/,/^\[Jack Dock Headphone\]$/p' \
  "$HOME/.config/alsa-card-profile/paths/analog-output-speaker.conf"
```

Ожидаемый фрагмент:

```ini
[Jack Headphone]
state.plugged = unknown
state.unplugged = unknown
```

Перезапустите пользовательский аудиостек:

```bash
systemctl --user restart \
  wireplumber.service pipewire.service pipewire-pulse.service
```

Воспроизведение в уже открытых приложениях может остановиться. Повторно
запустите его или обновите вкладку браузера после появления устройств.

## Проверка и переключение

На проверенной машине имя встроенного sink было таким:

```bash
sink=alsa_output.pci-0000_80_1f.3.analog-stereo
```

Проверьте оба порта и активный выбор:

```bash
pactl list sinks | grep -E \
  'analog-output-(speaker|headphones)|Active Port'
```

Оба порта должны иметь `availability unknown`, а не `not available`. После
этого GNOME может показывать `Speakers` и `Headphones` для ручного выбора.

Принудительно выбрать встроенные динамики можно без перезапуска:

```bash
pactl set-sink-port "$sink" analog-output-speaker
```

Короткая физическая проверка на 25% громкости:

```bash
pw-play --volume=0.25 --target="$sink" \
  /usr/share/sounds/alsa/Front_Center.wav
```

На проверенном ноутбуке фраза `Front Center` прозвучала из встроенных
динамиков при подключённой AUX-колонке.

Вернуть вывод на AUX:

```bash
pactl set-sink-port "$sink" analog-output-headphones
```

Если имя sink отличается, возьмите его из `pactl list short sinks`.

## После обновления PipeWire

Пользовательская копия имеет приоритет над системной и продолжит работать, но
не получит будущие изменения `analog-output-speaker.conf` автоматически.
После обновления `alsa-card-profiles` сравните файлы:

```bash
diff -u \
  /usr/share/alsa-card-profile/mixer/paths/analog-output-speaker.conf \
  "$HOME/.config/alsa-card-profile/paths/analog-output-speaker.conf"
```

В штатном случае функциональное отличие должно сводиться к
`state.plugged = unknown`. Если системный файл существенно изменился, снова
скопируйте его, повторите точечную замену и перезапустите аудиосервисы.

## Откат

Удалите только пользовательский override и перезапустите аудиостек:

```bash
rm "$HOME/.config/alsa-card-profile/paths/analog-output-speaker.conf"
systemctl --user restart \
  wireplumber.service pipewire.service pipewire-pulse.service
```

После отката при подключении AUX динамики снова будут помечаться как
недоступные. Системные файлы пакетов этим решением не изменяются.

## Источник

- [PipeWire: ALSA Card Profiles](https://pipewire.pages.freedesktop.org/pipewire/page_man_pipewire-props_7.html#alsa-card-profiles) — приоритет пользовательских ACP-файлов и каталоги `paths`/`profile-sets`.
