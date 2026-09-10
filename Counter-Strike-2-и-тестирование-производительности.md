# Counter-Strike 2: тестирование производительности

На этой конфигурации нативная Linux-версия Counter-Strike 2 после завершения
Vulkan shader pre-caching работает близко к Windows 11, но обнаружилась ещё одна
существенная особенность: **CS2 сама ограничивает процесс своими восемью
P-cores `0–7`**. Возврат доступа ко всем 24 ядрам дал воспроизводимый прирост не
только среднего FPS, но особенно редких низких значений P0.1.

![Схема изменения CPU affinity в CS2](https://raw.githubusercontent.com/wiki/noteMASTER11/Mechrevo-Yaoshi-Linux/assets/cs2-affinity-flow.png)

## Краткий результат

Сравнивались две серии по три идентичных прогона:

| Режим | Фактическая CPU affinity | Average FPS | P1 FPS | P0.1 FPS |
|---|---:|---:|---:|---:|
| Native baseline | `0–7` | 662,6 | 223,6 | 136,1 |
| Forced all cores | `0–23` | 714,5 | 242,0 | 172,0 |
| Изменение | — | **+7,8%** | **+8,2%** | **+26,4%** |

Во всех трёх all-core прогонах маска `0–23` сохранилась до конца теста. Средний
FPS по отдельным запускам составил `662,2 / 665,2 / 660,4` для baseline и
`716,3 / 715,6 / 711,5` для all-core. Стандартное отклонение Average FPS — всего
2,4 и 2,6 FPS соответственно, поэтому разница между сериями значительно больше
обычного межпрогонного разброса.

![Сравнение FPS и низких перцентилей](https://raw.githubusercontent.com/wiki/noteMASTER11/Mechrevo-Yaoshi-Linux/assets/cs2-fps-comparison.png)

## Проверенная система

| Компонент | Значение во время теста |
|---|---|
| Ноутбук | MECHREVO YAOSHI Series-X6AR55xY |
| CPU | Intel Core Ultra 9 275HX, 24 ядра/24 потока |
| Топология | CPU `0–7`: P-cores до 5,3–5,4 ГГц; CPU `8–23`: E-cores до 4,7 ГГц |
| GPU | NVIDIA GeForce RTX 5080 Laptop GPU, предел 175 Вт |
| RAM | 32 ГБ, около 30 ГиБ доступно системе |
| ОС | CachyOS, Linux `7.2.3-1-cachyos` |
| Драйвер NVIDIA | open kernel modules/userspace `610.57.04` |
| Сеанс | GNOME Wayland, масштаб 100% |
| CPU scaling | `intel_pstate`, governor `performance` |
| MangoHud | `0.8.4` |

Аппаратная идентификация и настройка видеокарты описаны на страницах
[[Точная конфигурация ноутбука]] и [[NVIDIA RTX 5080 и TGP]].

## Условия теста CS2

- дата измерения: 10 сентября 2026 года;
- нативная Linux-сборка CS2 и Vulkan renderer;
- Steam shader pre-caching полностью загружен, шейдеры скомпилированы до теста;
- карта [FPS Benchmark](https://steamcommunity.com/sharedfiles/filedetails/?id=3240880604);
- разрешение `1280×1024`, соотношение 4:3, изображение растянуто на панель;
- borderless window (`fullscreen=0`, `nowindowborder=1`), режим HiDPI игры отключён;
- VSync выключен, MSAA/CMAA выключены;
- shader, shadows, particles, ambient occlusion и filtering — минимум;
- texture detail — высокий (`videocfg_texture_detail=2`);
- low-latency setting — `1`;
- каждый отчёт VProf содержит 129 односекундных интервалов;
- по три прогона каждого варианта, запись экрана выключена;
- перед прогоном ожидалось охлаждение до CPU ≤65°C и GPU ≤50°C.

Игра запускалась непосредственно на workshop-карте:

```text
-condebug -flushlog -novid +map_workshop 3240880604 de_dust2
```

VProf давал Average FPS и P1. MangoHud записывал per-frame frametime и P0.1,
а NVML опрашивал GPU с интервалом 500 мс. Тяжёлые `perf stat`, `pidstat` и
GNOME Screencast для сравнительной серии не использовались: они сами способны
понизить результат CPU-bound теста.

## Почему обычного `taskset` перед запуском недостаточно

Steam и родительский процесс имели доступ к CPU `0–23`, но уже запущенный
процесс `cs2` во всех случаях показывал:

```text
Cpus_allowed_list: 0-7
```

Следовательно, параметр Steam вида `taskset -c 0-23 %command%` не решает
проблему: CS2 меняет affinity уже после запуска. Кроме того, `taskset -p` без
`--all-tasks` меняет маску только одного TID, что недостаточно для
многопоточного движка.

Минимальная ручная проверка и изменение всех уже созданных потоков:

```bash
pid="$(pgrep -n -x cs2)"
awk '/^Cpus_allowed_list:/{print FILENAME, $2}' /proc/"$pid"/task/*/status | sort -u
taskset --all-tasks --pid --cpu-list 0-23 "$pid"
awk '/^Cpus_allowed_list:/{print FILENAME, $2}' /proc/"$pid"/task/*/status | sort -u
```

В автоматической серии операция выполнялась после появления процесса CS2,
повторно при строке `VProfLite started` и затем проверялась раз в 10 секунд. Ни
в одном из трёх all-core тестов повторное применение не потребовалось.

## Ярлык GNOME «CS2 — все ядра»

Для обычной игры создан отдельный ярлык, который запускает CS2 штатным способом
через уже установленный Steam, находит нативный процесс `cs2` и поддерживает для
**каждого его потока** маску `0–23`. Проверка повторяется каждые две секунды,
поэтому лаунчер исправляет affinity и для новых потоков, и если сама игра снова
ограничит себя P-cores. Если CS2 уже работает, ярлык не открывает второй
экземпляр, а подключает контроллер к существующему процессу.

Готовый скрипт: [assets/cs2-all-cores.sh](https://raw.githubusercontent.com/wiki/noteMASTER11/Mechrevo-Yaoshi-Linux/assets/cs2-all-cores.sh).
Для него нужны `taskset` и `flock` из пакета `util-linux`; `notify-send`
используется только для необязательных уведомлений.

Установка скрипта:

```bash
install -Dm755 cs2-all-cores.sh "$HOME/.local/bin/cs2-all-cores"
```

Затем создать файл `~/.local/share/applications/cs2-all-cores.desktop`. В поле
`Exec` нужен абсолютный путь: переменная `$HOME` внутри desktop-файла не
раскрывается.

```ini
[Desktop Entry]
Type=Application
Version=1.0
Name=Counter-Strike 2 — All Cores
Name[ru]=Counter-Strike 2 — все ядра
Comment=Launch CS2 through Steam and keep all 24 CPU cores available
Comment[ru]=Запустить CS2 через Steam с доступом ко всем 24 ядрам CPU
Exec=/home/user/.local/bin/cs2-all-cores
Icon=steam
Terminal=false
Categories=Game;ActionGame;
Keywords=CS2;Counter-Strike;Steam;All Cores;
StartupNotify=true
PrefersNonDefaultGPU=true
```

После `update-desktop-database ~/.local/share/applications` пункт
**Counter-Strike 2 — все ядра** появляется в меню GNOME. Запуск именно через
`steam -applaunch 730`, а не бинарника игры напрямую, сохраняет штатный контекст
Steam и доступ к сервисам Valve.

Контроллер защищён `flock` от запуска нескольких копий и пишет только события
подключения и изменения affinity:

```bash
tail -f ~/.local/state/cs2-all-cores/affinity.log
```

Проверить фактическую маску во время игры можно отдельно:

```bash
pid="$(pgrep -n -x cs2)"
awk '/^Cpus_allowed_list:/{print $2}' /proc/"$pid"/task/*/status | sort -u
```

На описываемом Core Ultra 9 275HX ожидается единственная строка `0-23`. Для
процессора с другим числом логических CPU константу `CS2_CPUSET` в начале
скрипта необходимо изменить; допустимый системный диапазон показывает
`lscpu -e=CPU,ONLINE`.

## Полные результаты прогонов

| Режим | № | Avg FPS | P1 | P0.1 | P99 frame, мс | Max frame, мс | GPU avg, % | GPU avg, Вт | CPU avg, Вт |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0–7` | 1 | 662,2 | 229,3 | 136,9 | 4,511 | 29,482 | 66,3 | 106,4 | 73,9 |
| `0–7` | 2 | 665,2 | 203,9 | 137,8 | 4,537 | 89,542 | 68,2 | 108,0 | 76,2 |
| `0–7` | 3 | 660,4 | 237,6 | 133,6 | 4,651 | 128,710 | 67,2 | 108,5 | 75,8 |
| `0–23` | 1 | 716,3 | 245,2 | 165,4 | 4,292 | 19,875 | 72,9 | 112,5 | 62,8 |
| `0–23` | 2 | 715,6 | 232,9 | 172,4 | 4,311 | 26,770 | 73,8 | 112,6 | 64,4 |
| `0–23` | 3 | 711,5 | 248,0 | 178,1 | 4,292 | 45,818 | 73,7 | 114,2 | 65,1 |

Исходные машинно-читаемые данные опубликованы в
[CSV](https://raw.githubusercontent.com/wiki/noteMASTER11/Mechrevo-Yaoshi-Linux/assets/cs2-benchmark-2026-09-10.csv),
а изображения можно пересобрать
[генератором Matplotlib](https://raw.githubusercontent.com/wiki/noteMASTER11/Mechrevo-Yaoshi-Linux/assets/generate-cs2-benchmark-charts.py).

## Frametime и редкие выбросы

Средний P99 frametime уменьшился с 4,566 до 4,298 мс, то есть на 5,9%. Все три
значения P0.1 в all-core серии (`165,4–178,1 FPS`) выше всех трёх значений
baseline (`133,6–137,8 FPS`). Это сильнее обычного колебания одного запуска.

![Сравнение времени кадра](https://raw.githubusercontent.com/wiki/noteMASTER11/Mechrevo-Yaoshi-Linux/assets/cs2-frametime-comparison.png)

Среднее худшего единичного кадра снизилось с 82,58 до 30,82 мс, однако именно
эта метрика имеет большой разброс: baseline содержит выбросы 89,5 и 128,7 мс.
По трём прогонам нельзя обещать универсальное уменьшение максимума на 62,7%; для
вывода о редких статтерах нужны более длинные игровые сессии.

## Что происходило с CPU и GPU

![Аппаратная телеметрия](https://raw.githubusercontent.com/wiki/noteMASTER11/Mechrevo-Yaoshi-Linux/assets/cs2-hardware-telemetry.png)

| Среднее трёх прогонов | CPU `0–7` | CPU `0–23` | Изменение |
|---|---:|---:|---:|
| GPU utilization | 67,2% | 73,5% | **+9,3%** |
| GPU power | 107,6 Вт | 113,1 Вт | +5,1% |
| GPU maximum power | 145,6 Вт | 147,8 Вт | +1,5% |
| CPU Package Power | 75,3 Вт | 64,1 Вт | −14,9% |
| CPU maximum temperature | 93,7°C | 90,0°C | −3,7°C |
| GPU maximum temperature | 60,0°C | 61,0°C | +1,0°C |

Рост загрузки и мощности GPU согласуется с CPU/engine-side ограничением:
добавление E-cores позволило движку чаще подавать готовую работу RTX 5080. Это
не было переходом в чистый GPU limit — средняя загрузка видеокарты осталась ниже
100%, а её потребление намного ниже предела 175 Вт.

Снижение показаний CPU Package Power при более высоком FPS зафиксировано во всех
трёх прогонах, но требует отдельного подтверждения RAPL/OCCT. Его нельзя
автоматически трактовать как 15-процентное улучшение энергоэффективности: могло
измениться распределение работы и частот между P- и E-cores, а MangoHud
усредняет опубликованные системой счётчики.

## Практический вывод

Для **этого ноутбука, этой версии CS2 и этой карты** разрешение CPU `0–23`
выгоднее нативной маски `0–7`: Average FPS вырос примерно на 8%, P0.1 — на 26%,
а GPU стал заметно лучше загружен. Рабочий launcher должен применять affinity к
уже запущенной игре и ко всем её потокам, а не только оборачивать `%command%`.

Результат не следует переносить без проверки на другие процессоры и карты:
выборка содержит только шесть запусков на одной гибридной архитектуре. После
крупного обновления CS2, ядра, NVIDIA или Mesa тест следует повторить с
скомпилированным shader cache и теми же настройками.

См. также [[OCCT и мониторинг мощности]] — получение CPU Package Power и
датчиков RTX 5080, а также [[Проверка всех функций]].
