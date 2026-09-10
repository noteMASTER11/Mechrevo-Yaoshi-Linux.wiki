# Профили CPU и EPP

EPP (`energy_performance_preference`) подсказывает драйверу частоты, что
предпочесть: экономию или быстродействие. Ядро остаётся источником
истины: TCC должен выбирать только из объявленных им значений.

## Предусловия

- Установлен `tuxedo-control-center-mechrevo 3.0.9-9`.
- `tccd.service` активен, `uccd.service` не активен.
- Сначала фиксируется исходное состояние; значения `sysfs` вручную не меняются.

## Зачем нужен патч

Linux 7 может отвергнуть EPP, которое TCC ожидает увидеть.
[Патч цикла проверки](https://github.com/noteMASTER11/Mechrevo-Yaoshi-Linux/blob/main/patches/tuxedo-control-center/3.0.9/0002-epp-validation-loop.patch)
прекращает повторы после отказа ядра. Он не фальсифицирует EPP и не меняет лимиты CPU.

## Команды

Посмотрите драйвер, governor, EPP и доступные EPP для всех policy:

```bash
for p in /sys/devices/system/cpu/cpufreq/policy*; do
  printf '\n%s\n' "$p"
  grep -H . "$p"/{scaling_driver,scaling_governor,energy_performance_preference,energy_performance_available_preferences} 2>/dev/null || true
done
```

Затем в TCC по очереди выберите один тихий/экономичный и один производительный
профиль. После каждого переключения повторите чтение и проверьте журнал:

```bash
journalctl -b -u tccd.service --no-pager | grep -Ei 'epp|energy|profile|error|fail' || true
```

## Ожидаемый результат

Выбранный профиль сохраняется, TCC не переключает его по кругу, а текущее EPP
входит в `energy_performance_available_preferences`. EPP может различаться между policy.

## Если не сработало

- Если EPP-файлов нет, проверьте `scaling_driver` и параметры загрузки: патч TCC не
  создаёт ядерный интерфейс.
- Не записывайте значение, которого нет в `available_preferences`.
- Если профиль дёргается, остановите TCC и убедитесь, что нет второго power-profile daemon.

## Откат

Верните в TCC исходный профиль. Если проблема появилась только с патчем, откатите
пакет TCC по разделу [[TUXEDO Control Center]].
