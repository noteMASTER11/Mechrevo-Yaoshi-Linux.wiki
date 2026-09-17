# Статтеры CS2 в Arms Race и Deathmatch на гибридном Intel

На MECHREVO YAOSHI X6AR55xY нативная Linux-версия Counter-Strike 2 могла
работать ровно в обычном соревновательном режиме, но начинала заметно
дёргаться в Arms Race и Deathmatch. Особенно быстро проблема проявлялась на
`ar_shoots` и `ar_pool_day`, где игроки постоянно умирают и возрождаются.

Причина оказалась не в нехватке мощности, сети, температуре или компиляции
Vulkan-шейдеров. CS2 создавал 23 рабочих потока `GlobPool/*`, но ограничивал
их теми же восемью P-ядрами `0–7`, на которых оставались главный и
рендер-потоки. В насыщенных событиями режимах это создавало CPU pressure и
задерживало подготовку кадров. Минимальная коррекция — разрешить **только**
`GlobPool/*` выполняться на CPU `0–23`, не меняя affinity остальных потоков —
устранила наблюдаемые статтеры в контрольном прогоне.

> Это результат контролируемого A/B-теста на одной конкретной системе и двух
> игровых сессиях, а не обещание для любого процессора. Номера CPU ниже
> применимы только после проверки топологии конкретной машины.

![Сводка A/B-теста](assets/cs2-stutter-ab-summary.png)

## Короткий результат

| Карта | Метрика | До: `GlobPool 0–7` | После: `GlobPool 0–23` |
|---|---:|---:|---:|
| Shoots | p99 frametime | 17,17 мс | **5,75 мс** |
| Shoots | кадры дольше 8,33 мс | 9,94% | **0%** |
| Shoots | CPU PSI instant p95 | 50,81% | **7,95%** |
| Shoots | медианная загрузка GPU | 46% | **61%** |
| Pool Day | p99 frametime | 12,54 мс | **7,01 мс** |
| Pool Day | кадры дольше 8,33 мс | 5,27% | **0,08%** |
| Pool Day | CPU PSI instant p95 | 42,58% | **8,46%** |
| Pool Day | кадры дольше 16,67 мс | 0,10% | **0%** |

После изменения пользователь субъективно не наблюдал лагов, а график
frametime был почти плоским. Телеметрия согласуется с этим наблюдением:
исчез длинный хвост задержек, а CPU pressure снизился в несколько раз.

![Перцентили frametime](assets/cs2-stutter-frametime-percentiles.png)

## Конфигурация теста

- ноутбук: MECHREVO YAOSHI Series-X6AR55xY;
- CPU: Intel Core Ultra 9 275HX;
- GPU: NVIDIA GeForce RTX 5080 Laptop GPU, 16 ГБ VRAM;
- ядро: `7.2.4-3-cachyos`;
- CS2: нативная Linux-версия через Steam Linux Runtime 3;
- рендер: Vulkan;
- MangoHud: `0.8.4`;
- governor: `performance`;
- P-кластер: логические CPU `0–7`, до 5,3–5,4 ГГц;
- E-кластер: логические CPU `8–23`, до 4,7 ГГц.

Шейдерный кэш Valve не удалялся и не заменялся. Перед тестом Steam полностью
обработал 1 390 053 Vulkan pipelines для AppID 730. В обоих прогонах
использовались одинаковые игровые настройки, кэш и обычный Steam-запуск.
Единственной экспериментальной переменной второго прогона была маска
`GlobPool/*`.

Интервалы определялись по `console.log`: от создания физики карты до начала
смены карты или выхода. Первые пять секунд каждого интервала исключены как
загрузочный переход. В итоговую выборку вошли:

| Прогон | Shoots | Pool Day | Всего кадровых измерений |
|---|---:|---:|---:|
| До | 363 с | 97 с | 4 590 |
| После | 113 с | 252 с | 3 647 |

Оба записанных A/B-интервала относятся к Arms Race. Deathmatch входил в
исходно наблюдавшийся сценарий, но в этот сравнительный замер отдельно не
записывался; выводы для него пока следует считать переносом подтверждённого
механизма, а не отдельным измерением.

MangoHud записывал frametime каждые 100 мс. Отдельный сборщик каждые 500 мс
сохранял CPU PSI, загрузку процесса, NVIDIA NVML-телеметрию, память, I/O,
датчики и состояние потоков CS2.

## Как нашли источник проблемы

### 1. Это не GPU bottleneck

Во время старого статтера загрузка GPU падала одновременно с ростом
frametime. Это означает, что видеокарта не была перегружена — она ждала
работу со стороны CPU. На Shoots после исправления медианная загрузка GPU
выросла с 46% до 61%, а её нижний дециль — с 23% до 43%.

На Pool Day медиана GPU сама по себе не выросла: 46% до изменения и 42,5%
после. Однако p99 frametime и CPU PSI резко улучшились. Поэтому загрузку GPU
нельзя использовать как единственный критерий; решающими сигналами здесь
были frametime и CPU pressure.

![CPU pressure и загрузка ресурсов](assets/cs2-stutter-resource-pressure.png)

### 2. Это не температурный троттлинг

В проблемном прогоне P-ядра продолжали работать примерно на 5,2 ГГц.
Максимум CPU Package составил около 92 °C, отдельного ядра — около 96 °C при
пороговом значении 105 °C. В journal не было сообщений о thermal throttling,
NVIDIA Xid, DRM reset или сбросе GPU.

Высокая температура сама по себе не доказывает троттлинг. Для него должны
совпасть снижение частоты или лимит производительности и соответствующий
системный сигнал; здесь этого не было.

### 3. Это не нехватка памяти или I/O

- memory PSI оставался равным нулю;
- I/O PSI был ниже 1%;
- major page faults во время игры отсутствовали;
- использовалось до примерно 8,9 ГБ из 16 ГБ VRAM;
- ошибок `vmaAllocateMemory`, Vulkan timeout или GPU reset не зафиксировано.

### 4. Это не runtime-компиляция шейдеров

Шейдерный кэш был полностью подготовлен заранее. В консольном логе не было
сообщений о pipeline compilation, shader compile или Vulkan timeout во время
проблемных эпизодов. После изменения только CPU affinity статтеры исчезли с
тем же кэшем, поэтому шейдерная гипотеза не объясняет A/B-разницу.

### 5. Размещение потоков объясняет все наблюдения

Нативно CS2 видел 24 логических CPU, создал `GlobPool/0` … `GlobPool/22`, но
все 23 рабочих потока имели `Cpus_allowed_list: 0-7`. Главный поток и
`VKRenderThread` находились там же. В результате множество runnable-задач
конкурировало за восемь P-ядер, а E-кластер почти не участвовал.

После расширения affinity только для `GlobPool/*` рабочие потоки начали
равномерно выполняться на CPU `0–23`, тогда как главный поток и
`VKRenderThread` сохранили маску `0–7`.

![Фактическое размещение GlobPool](assets/cs2-stutter-globpool-placement.png)

Linux PSI описывает долю времени, когда задачи задерживаются из-за дефицита
ресурса. Для CPU строка `some` в `/proc/pressure/cpu` показывает время, когда
хотя бы одна задача ждала доступный процессор. На Shoots instant p95 снизился
с 50,81% до 7,95%; на Pool Day — с 42,58% до 8,46%.

![Причинная цепочка](assets/cs2-stutter-causal-chain.png)

## Почему проблема сильнее в Arms Race и Deathmatch

Точный внутренний состав задач Source 2 закрыт, поэтому следующий шаг —
обоснованная интерпретация, а не прямое доказательство по исходному коду.
Частые смерти и возрождения создают больше коротких всплесков работы:
создание и удаление сущностей, обновление сетевого состояния, эффекты,
анимации, звук и подготовка ресурсов. В обычном режиме событий в единицу
времени меньше, поэтому тот же неудачный placement может не достигать порога,
при котором начинает голодать render thread.

Временные графики показывают разницу на обеих картах. После коррекции
односекундный p95 почти всё время остаётся ниже линии 8,33 мс.

![Frametime во времени](assets/cs2-stutter-frametime-timeline.png)

## Постоянный ярлык с точечной коррекцией

В Wiki лежат три готовых файла:

- [контроллер affinity](assets/cs2-globpool-affinity);
- [лаунчер Steam](assets/cs2-globpool-launcher);
- [ярлык приложения](assets/cs2-globpool.desktop).

Установка для пользователя `/home/user`:

```bash
git clone https://github.com/noteMASTER11/Mechrevo-Yaoshi-Linux.wiki.git
cd Mechrevo-Yaoshi-Linux.wiki

install -Dm755 assets/cs2-globpool-affinity \
  /home/user/.local/libexec/cs2-globpool-affinity
install -Dm755 assets/cs2-globpool-launcher \
  /home/user/.local/bin/cs2-globpool
install -Dm644 assets/cs2-globpool.desktop \
  /home/user/.local/share/applications/cs2-globpool.desktop
update-desktop-database /home/user/.local/share/applications
```

После этого в меню появляется **Counter-Strike 2 — исправленный GlobPool**.
Ярлык:

1. запускает временный пользовательский systemd unit;
2. ждёт процесс с точным именем `cs2`;
3. меняет affinity только у потоков, имя которых начинается с `GlobPool/`;
4. запускает AppID 730 обычной командой Steam;
5. автоматически завершает контроллер после выхода из игры.

Если процесс CS2 так и не появился, ожидающий unit сам завершится через
10 минут, поэтому отменённый запуск не оставляет постоянного фонового процесса.

Параметры запуска Steam остаются пустыми. Обычный запуск CS2 из библиотеки
Steam работает без этой коррекции.

### Проверка во время игры

```bash
pid=$(pgrep -n -x cs2)

printf 'main: '
awk '/^Cpus_allowed_list:/ {print $2}' "/proc/$pid/status"

for task in "/proc/$pid"/task/*; do
  name=$(<"$task/comm")
  case "$name" in
    GlobPool/*|VKRenderThread)
      mask=$(awk '/^Cpus_allowed_list:/ {print $2}' "$task/status")
      printf '%-16s %s\n' "$name" "$mask"
      ;;
  esac
done | sort -V
```

Ожидаемый результат:

```text
main:            0-7
GlobPool/0       0-23
...
GlobPool/22      0-23
VKRenderThread   0-7
```

Последний журнал применённых изменений находится в
`~/.local/state/cs2-globpool-affinity/affinity.csv`.

### Откат

```bash
systemctl --user stop cs2-globpool-affinity.service 2>/dev/null || true
unlink /home/user/.local/share/applications/cs2-globpool.desktop
unlink /home/user/.local/bin/cs2-globpool
unlink /home/user/.local/libexec/cs2-globpool-affinity
update-desktop-database /home/user/.local/share/applications
```

WireGuard, системные профили CPU, TUXEDO Control Center, Steam shader cache и
файлы самой игры этот ярлык не изменяет.

## Ограничения и обслуживание

- На другом CPU сначала определить P/E-топологию через `lscpu -e=CPU,CORE,MAXMHZ`.
- Нельзя слепо переносить маску `0–23` на машину с другим числом CPU.
- Valve может изменить имена или назначение потоков; после крупного обновления
  нужно повторить проверку через `/proc/$pid/task/*/comm`.
- Один успешный A/B-прогон показывает сильную причинную связь, но полезно
  повторить тест после крупных обновлений CS2, ядра или Steam Runtime.
- Это точечный workaround для Linux-версии CS2, а не исправление движка.

Полная таблица метрик: [cs2-stutter-ab-metrics.csv](assets/cs2-stutter-ab-metrics.csv).
Скрипт генерации всех графиков: [generate-cs2-stutter-charts.py](assets/generate-cs2-stutter-charts.py)
(для повторного запуска нужны исходные каталоги CSV-телеметрии).

## Связанные upstream-наблюдения

- [ValveSoftware/csgo-osx-linux #4415](https://github.com/ValveSoftware/csgo-osx-linux/issues/4415)
  описывает необычное поведение CS2 на гибридном Intel и зависимость
  производительности от присутствия E-ядер.
- [ValveSoftware/csgo-osx-linux #4294](https://github.com/ValveSoftware/csgo-osx-linux/issues/4294)
  связывает низкую загрузку GPU в Linux с CPU scheduling/thread placement;
  issue закрыт как дубликат #3338.
- [ValveSoftware/csgo-osx-linux #3307](https://github.com/ValveSoftware/csgo-osx-linux/issues/3307)
  фиксирует похожие «heartbeat» статтеры: CPU выполняет работу, а загрузка GPU
  падает.
- [Документация Linux PSI](https://docs.kernel.org/accounting/psi.html)
  объясняет `some`, `avg10` и накопительный счётчик stall time.

См. также [[Counter-Strike 2 и тестирование производительности]] — прежние
FPS-тесты, MangoHud/NVML-телеметрия и история экспериментов с affinity.
