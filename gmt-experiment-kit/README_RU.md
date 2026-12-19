# Экспериментальный комплект GMT на Unitree G1 / MuJoCo

## Цель
Сначала получить воспроизводимую количественную оценку готовой политики GMT, не меняя её веса и алгоритм управления. Затем проверить устойчивость трекинга к небольшому начальному отклонению состояния. Это эксперимент на полноценной модели гуманоидного робота, а не переобучение политики без будущих референсов.

## Что входит
- `scripts/patch_sim2sim.py` — добавляет опциональное логирование в закреплённый `sim2sim.py`; делает резервную копию.
- `scripts/analyze_results.py` — сводная таблица и графики по CSV.
- `configs/experiment_matrix.csv` — план испытаний.
- `run_baseline.sh` и `run_robustness.sh` — примеры базовых и возмущённых запусков.
- `REPORT_TEMPLATE.md` — каркас отчёта.

## A. Установите патч
Активируйте то же conda-окружение `gmt`, в котором уже запускается демонстрация. Если используете архив `gmt-project-experiment-ready.zip`, выполните команду из корня проекта (папки `mpc`):

```bash
python3 gmt-experiment-kit/scripts/patch_sim2sim.py gmt-demo/humanoid-general-motion-tracking-2a590de25a1eb08e47491977a738549c22f16e1f
```

Если папка GMT называется иначе, укажите фактический путь к ней. Если скачали только отдельный `gmt-experiment-kit.zip`, замените пути на абсолютные. Не запускайте патчер на другой версии репозитория без проверки. Патч рассчитан на pinned commit `2a590de25a1eb08e47491977a738549c22f16e1f`, который загружает ваш `run.py`. Он должен остановиться без изменений, если структура исходника не совпала. Затем:

```bash
cd gmt-demo/humanoid-general-motion-tracking-2a590de25a1eb08e47491977a738549c22f16e1f
python3 -m py_compile sim2sim.py
python3 sim2sim.py --help
```

Патч создаёт `sim2sim.py.gmt-original` как резервную копию. Чтобы откатить изменения, выполните:
```bash
mv sim2sim.py.gmt-original sim2sim.py
```

## B. Smoke test
Из папки официального репозитория:

```bash
python3 sim2sim.py --robot g1 --motion_file walk_stand.pkl --duration 4 --metrics_csv ../../results/gmt/walk_stand_baseline.csv
```

Перед выбором длительности посмотрите реальную длину motion clip (используйте доверенный файл из официального репозитория):

```bash
python3 ../../gmt-experiment-kit/scripts/inspect_motion.py assets/motions/walk_stand.pkl
```

Для оценки одного прохода задавайте `--duration` не больше длительности клипа. `MotionLib` циклически повторяет референс после его конца, поэтому более длинный прогон уже содержит повтор движения.

Убедитесь, что:
- робот устойчиво движется, как и до патча;
- CSV создан и содержит много строк;
- значения `joint_rmse_rad` и `base_position_error_m` конечны;
- baseline не помечен как падение без видимой причины.

В первом запуске не включайте `--record_video`: запись видео может замедлить прогон и не нужна для измерения. После проверки метрик снимите видео отдельно: `python sim2sim.py --robot g1 --motion_file walk_stand.pkl --duration 8 --record_video`. Видео сохраняется в `mujoco_videos/`.

## C. Основной эксперимент
Не меняйте checkpoint, PD-параметры, motion-файл, control timestep и остальные настройки. Для каждого испытания запускайте новый процесс, чтобы начальное состояние было одинаковым. Сначала выполните baseline, затем небольшие симметричные возмущения обоих hip-pitch суставов:

```bash
mkdir -p ../../results/gmt

python3 sim2sim.py --robot g1 --motion_file walk_stand.pkl --duration 8 \
  --metrics_csv ../../results/gmt/walk_base.csv

python3 sim2sim.py --robot g1 --motion_file walk_stand.pkl --duration 8 \
  --initial_hip_pitch_perturbation_deg 3 \
  --metrics_csv ../../results/gmt/walk_hipplus3.csv

python3 sim2sim.py --robot g1 --motion_file walk_stand.pkl --duration 8 \
  --initial_hip_pitch_perturbation_deg -3 \
  --metrics_csv ../../results/gmt/walk_hipminus3.csv

# Try +/-6 degrees only after smaller perturbations are safe and informative.

python3 sim2sim.py --robot g1 --motion_file airkick_stand.pkl --duration 8 \
  --metrics_csv ../../results/gmt/airkick_base.csv
```

Если motion clip короче 8 секунд, не интерпретируйте продолжение стояния после окончания клипа как полноценный трекинг движения. Посмотрите, когда заканчивается референс; при необходимости уменьшите `--duration` до длительности клипа. Проверьте доступные файлы в `assets/motions/`.

**Важно:** начальное возмущение — это небольшое добавление угла к двум hip-pitch суставам. Оно может сделать начальное состояние менее физически согласованным с первым кадром, что и является проверкой восстановления. Если 3° уже вызывает падение, не запускайте 6° автоматически; сначала проверьте baseline и уменьшите возмущение.

## D. Анализ
Из корня вашего проекта запустите:

```bash
python3 gmt-experiment-kit/scripts/analyze_results.py results/gmt/*.csv --out results/gmt/analysis
```

Будут созданы:
- `summary.csv`
- `joint_rmse_vs_time.png`
- `base_position_error_vs_time.png`
- `per_joint_rmse.csv` — RMSE каждого из 23 суставов для каждого прогона

CSV содержит ошибки по каждому из 23 суставов на каждом шаге управления. Итоговый `joint_rmse_mean_rad` — RMS по покадровому RMSE; `base_position_rmse_m` — RMS нормы ошибки позиции корня. Это наши собственные метрики и не должны называться MPJPE/MPKPE из статьи GMT.

## E. Повторяемость и честная интерпретация
1. Сохраните исходные CSV, не перезаписывайте результаты вручную.
2. Выполните baseline дважды. При детерминированном окружении результаты должны быть близкими; если нет — зафиксируйте возможный источник недетерминизма.
3. Повторите возмущённые случаи хотя бы дважды, если время позволяет.
4. Сравнивайте парные условия по одному и тому же движению и горизонту времени.
5. Если прогон падает, сохраняйте его и сообщайте время падения. Не удаляйте неудачный результат.
6. Не утверждайте, что это доказывает превосходство GMT над другой политикой: пока мы оцениваем одну готовую политику.
7. Не утверждайте, что это сравнение политик с будущими референсами и без них: для такого вывода нужны отдельно обученные/предоставленные политики.

## Ограничения текущей версии
- Автоматический детектор падения основан на высоте корня `fall_height` (по умолчанию 0.45 м). Его надо визуально проверить для выбранного motion clip.
- Позиция корня и суставные углы — первые количественные метрики; они не заменяют полноценную оценку всех ключевых точек тела.
- Начальное возмущение меняет только оба hip-pitch сустава, не моделирует толчок и не является внешним воздействием.
- Видеозапись и количественные прогоны лучше делать раздельно.
- Патч не изменяет входы, действия, веса или PD-управление GMT, но добавляет вычисление и сохранение метрик.

## Ссылки
- Официальный GMT pinned commit: https://github.com/zixuan417/humanoid-general-motion-tracking/tree/2a590de25a1eb08e47491977a738549c22f16e1f
- Официальный `sim2sim.py`: https://github.com/zixuan417/humanoid-general-motion-tracking/blob/2a590de25a1eb08e47491977a738549c22f16e1f/sim2sim.py
- FORC: https://simeon-ned.github.io/forc/
