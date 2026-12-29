# JSON · Геймплей

> Отдельный срез addition_v2.5.json. Не заменяет автоматически HTML. Имена ключей сохранены для трассировки.

Матрица готовности: см. `aud-04` (дизайн/прототип/плейтест/производство).

- **core_loop**: Рубеж → Подготовка → Мост (опц.) → Проходчик → Миссия → (Каскад?) → Эвакуация → Коммит → Рубеж → Город → Сон/2 дня → Снова
## tempo

- **normal_raid_min**: 25
- **normal_raid_max**: 40
- **long_raid_min**: 40
- **long_raid_max**: 60
### prohodchik_sec

- 60
- 120


## death_system

### chronoanchor

- **effect**: Смерть → мгновенный возврат в Рубеж. Лут потерян.
- **when**: Всегда

### downed_coop

- **bleedout_sec**: 25
- **stabilize_sec**: 4
- **stabilize_freeze_sec**: 20
- **revive_sec**: 6
- **revive_hp**: 25
- **concussion_sec**: 10
#### diminishing_stabilize

- 20
- 10
- 0


### reankor

- **effect**: Возрождение на миссии. Сжигает 50% DATA чипа
- **uses_per_raid**: 1
- **spawn_distance**: 10-20м от Проходчика
- **spawn_condition**: Голый (ОКО + фонарь + маска)

### coop_death

- **host_dies**: Возврат в свой Рубеж. Гость остаётся на миссии
- **guest_dies**: Возврат в Рубеж хоста. Хост остаётся
- **both_die**: Оба в Рубеже хоста. Вайп
- **oko_chip**: Напарник забирает чип → умерший получает до 75% DATA

### disconnect

- **host_pre_commit**: Контракт аннулирован. Стартовый лодаут возвращается. Расходники НЕ откатываются
- **host_commit**: Считается сохранённым
- **guest**: Смерть на месте ('Срыв синхронизации'). Тело остаётся
- **commit_window**: с первой эвакуации ≥1 живого игрока Коммит фиксирует результат (М4); повторная эвакуация чипа ОКО начисляет DATA после дисконнекта хоста (решение автора 2026-12-29, Q4)


## cascade

- **start**: 0
- **scale_max**: 100
- **strike_at**: 100
- **reset_to**: 30
### growth_per_minute (T0–T3 — тир миссии)

- **T0**: 1.0
- **T1**: 1.4
- **T2**: 1.8
- **T3**: 2.2
- **Prometey_VS**: 2.5

### adders

- **anomalous_container_open**: 8
- **echolocator_pulse**: 2
- **suture_protocol_start**: 10
- **artifact_no_container_per_min**: 0.8
- **overweight_per_10kg**: 5

### telegraphs

- **70**: Гул, частицы, предвестники мира
- **85**: Сильные HUD-глитчи
- **95**: Редкое предупреждение АИДЫ (без таймера)

### post_packages

- ANOM
- ENEMY
- LOOT
- TOPO (редко)

- **no_softlock_rule**: Изменения НЕ отрезают путь к Проходчику, цели миссии, трупам игроков без альтернативы

## oko_echolocator

- **philosophy**: HUD = приборы визора. Запрещены подсветки силуэтов и рентген
- **navigation**: Компас-полоса + планшет в руках (блокирует стрельбу). Мини-карты нет
### radius_m

- 25
- 40

- **cooldown_sec**: 8
### highlight_sec

- 3
- 5

- **cost_cascade_risk**: 2
### highlights

#### geometry

- **visual**: Wireframe 1-2с
- **accuracy**: Высокая

#### anomalies

- **visual**: Цветное свечение
- **accuracy**: Высокая

#### loot_containers

- **visual**: Слабый контур
- **accuracy**: Средняя

#### moving_enemies

- **visual**: Облако активности
- **accuracy**: Низкая

#### static_enemies

- **visual**: Не видны
- **accuracy**: —


### enemy_reaction

- **Gluhar**: Слышит импульс в радиусе ~20м, агрится на точку запуска
- **Syshchik**: Может использовать импульс для смены позиции


## noise_and_communication

### sources

| source | radius_m | cascade_add |
| --- | --- | --- |
| Бег/спринт | 10-15 | 0 |
| Выстрелы без глушителя | 30-50 | 0 |
| Выстрелы с глушителем | 10-15 | 0 |
| Эхолокатор | 15-20 | 2 |
| Рация | 5-10 | 0 |
| Приманочный пинг | В точке пинга | 0 |
| Саботаж/вскрытия | 15-25 | 0 |
| Гранаты/взрывы | 40-60 | 0 |

### radio

- **type**: Предмет-слот
- **function**: Глобальные команды + пинги
- **jamming**: Подвалы, аномалии, Каскад

### lure_ping

- **only_via**: рация
- **cooldown_sec**: 120
- **effect**: Шум в точке пинга (не у отправителя)
- **aggro**: Чувствительные монстры + люди

### ping_system

- **enemy**: Угроза + (атака/ждём/обход)
- **loot**: Маркер + (мне нужно/бери ты)
- **point**: Движение/тихо/опасно
- **ally**: Статус + (помоги/дай патроны)


## inventory

### layers

- **pockets**: 2 слота. Мелочь
- **unload**: 4 слота. Магазины, медкиты
- **backpack**: Тетрис-сетка
- **belt**: 2 слота артефактов
- **weapons**: 2 слота + нож

### backpacks

| name | grid | weight_kg | cost |
| --- | --- | --- | --- |
| Малый | 2×3=6 | 1 | Старт |
| Средний | 3×4=12 | 2 | 150 Ж |
| Большой | 4×5=20 | 3 | 400 Ж |
| Военный | 5×6=30 | 4 | 800 Ж, репутация Свой |

### weight

- **base_kg**: 25
- **overload_effect**: >25 кг: скорость −30%, стамина −50%, +5 Каскад за каждые 10 кг
- **critical_effect**: >35 кг: скорость −60%, нельзя бежать

### item_weights

- **weapon_kg**: 2-5
- **ammo_per_unit_kg**: 0.01
- **components_kg**: 0.5-2
- **junk_kg**: 0.1-0.5
- **medicine_kg**: 0.1-0.3


## loot

### categories

- Components
- Valuables
- Med
- Ammo
- ToolsKits
- Attachments
- RareTech
- Plates

### loot_budget_weights

#### T1

- **Components**: 55
- **Valuables**: 20
- **Med**: 8
- **Ammo**: 8
- **ToolsKits**: 4
- **Attachments**: 4
- **RareTech**: 1
- **Plates**: 0

#### T2

- **Components**: 50
- **Valuables**: 20
- **Med**: 7
- **Ammo**: 7
- **ToolsKits**: 4
- **Attachments**: 8
- **RareTech**: 3
- **Plates**: 1

#### T3

- **Components**: 45
- **Valuables**: 20
- **Med**: 6
- **Ammo**: 6
- **ToolsKits**: 4
- **Attachments**: 10
- **RareTech**: 6
- **Plates**: 3


### depletion

- **rule**: Точка истощается после обыска. Каскад НЕ обновляет лут в старых точках
- **refresh**: ИЛИ 2 игровых дня, ИЛИ 2 цикла сна
- **cascade_opens_new**: True
#### timers

- **ordinary**: 2 цикла
- **valuable**: 3 цикла
- **anomalous**: 5 циклов
- **quest**: Одноразовая

- **no_aida_comments**: True

### containers

| name | method | time_s | risk |
| --- | --- | --- | --- |
| Открытый ящик | Сразу | 0 | — |
| Запертый ящик | Слом | 3 | Шум |
| Шкаф с замком | Взлом | 5 | — |
| Сейф | Взлом/ключ | 8 | — |
| Военный контейнер | Ключ/взлом | 10 | Шум |
| Бочка | Выстрел/слом | 2 | Шум |
| Аномальный контейнер | Эхолокатор | 5 | +8 Каскад |

### loot_point_probability_example

- **empty_junk**: 40%
- **basic_components**: 25%
- **medicine**: 15%
- **valuable_components**: 10%
- **lore_quest**: 5%
- **rare**: 5%


## weapon_mastery

### axis1_platform

- **range**: 0-7
#### affects

- ADS
- стабильность
- отдача
- перезарядка
- устранение клина

- **not_affects**: Урон

### axis2_slots

- **range**: 0-3
#### slots

- Barrel
- Optic
- Magazine
- Grip-Stock
- Underbarrel
- Special


### adaptation_penalty

| unknown | effective | penalty |
| --- | --- | --- |
| 0 | = платформы | Нет |
| 1 | -1 | ADS −8%, отдача +10%, перезарядка +8% |
| 2 | -2 | ADS −16%, отдача +20%, перезарядка +16% |
| 3+ | -3 (кап) | ADS −24%, отдача +30%, перезарядка +24% |


## weapon_as_resource

### params

- **COND**: 0..1, износ, лечится ремонтом
- **DIRT**: 0..1, грязь, лечится чисткой

### jams

| type | time_s |
| --- | --- |
| Осечка | 0.8-1.2 |
| Невыброс | 1.5-2.2 |
| Двойная подача | 2.5-3.5 |

- **anti_series**: После клина 6с JamChance ×0.25
### cleaning_kits

| name | recipe | effect |
| --- | --- | --- |
| Cleaning kit | SOL×2 + CLO×1 | DIRT −0.60 |
| Field repair kit | SCR×3 + SOL×2 + POL×1 | COND +0.15 (кап 0.70), DIRT −0.20 |
| Full repair | Рубеж/город | COND → 1.0, DIRT → 0.0 |

- **repair_formula**: RepairCostЖ = BasePriceЖ × (DurabilityLost% / 100) × 1.15
### base_prices

- **pistols**: 200
- **shotguns**: 350
- **ar_smg**: 420
- **rifles**: 500
- **heavy**: 650


## armor_and_calibers

### calibers

| caliber | pen | craft | note |
| --- | --- | --- | --- |
| 12g buck | 0 | True |  |
| 9×18 | 1 | True |  |
| 5.45×39 | 2 | True |  |
| 7.62×39 | 2 | True |  |
| 7.62×25 | 2 | False |  |
| 12g slug | 2 | False | Редкий дроп |
| 7.62×54R | 3 | False |  |
| 9×39 | 3 | False |  |
| Револьверный | 3 | False |  |
| 14.5 | 4 | False |  |
| Энерго/МЗ | 4 | False |  |

### armor_classes

| ac | name | material |
| --- | --- | --- |
| 1 | Лёгкая | Керамика |
| 2 | Средняя | Сталь |
| 3 | Тяжёлая | Титан |
| 4 | MZ composite | Post-MVP |

- **formula**: Δ = Pen − AC; BodyFrac: Δ<0→0.20, Δ=0→0.30, Δ>0→0.40
### materials

| name | plate_mult | durability |
| --- | --- | --- |
| Керамика | 1.0 | 2-3 попадания |
| Сталь | 0.8 | 4-5 |
| Титан | 0.7 | 6-7 |
| MZ composite | 0.5 | Очень высокая |


## health_and_statuses

- **hp**: 100
- **segments**: 4
- **segment_hp**: 25
- **regen**: Только сегмент 1, вне боя
### status_bible

### 1
- **category**: CAT_A: Травмы
##### statuses

- Кровотечение
- Перелом
- Ожог
- Обморожение

- **max_stack**: 2
- **priority**: high
### 2
- **category**: CAT_B: Токсины
##### statuses

- Отравление
- Радиация
- Токс-накопление

- **max_stack**: 2
- **priority**: medium
### 3
- **category**: CAT_C: Аномальные
##### statuses

- Контаминация MZ
- Искажение

- **max_stack**: 1
- **priority**: high
### 4
- **category**: CAT_D: Невро
##### statuses

- Псих-атака
- Когнитивные помехи

- **max_stack**: 1
- **priority**: medium
### 5
- **category**: CAT_E: Боевые
##### statuses

- Контузия

- **max_stack**: 1
- **priority**: low
### 6
- **category**: CAT_F: Паразитология
##### statuses

- Паразит

- **max_stack**: Бинарно
- **priority**: high


## anomalies

| id | name | type | counter | reward |
| --- | --- | --- | --- | --- |
| A1 | Масс-сдвиг | Gravity | Край зоны, бросок предмета | SCR/MEC |
| A2 | Грозовой узел | Electric/EMP | Тайминг пульсов, обход | ELE/CAB/BAT |
| A3 | Реагентный туман | Toxic | Противогаз + фильтры | CHE/SOL/WAT |
| A4 | Хроно-затор | Temporal | Короткие заходы, по одному | OPT/документы |
| A5 | Эхо-контуринг | Audio deception | Эхолокатор, визуальная проверка | Лор-тайники |
| A6 | Сшивка топологии | Interactive | Протокол 1 / Протокол 2 | DATA/маршрут |

## sutures

- **description**: Архитектурный узел несовпадения слоёв. Трещина с пурпурным свечением. Рядом физическая дверь/люк
- **frequency**: 1-2 на миссию
### protocol1_harvest

- **time_sec**: 5
- **reward**: DATA + шанс артефакта
- **cost**: +10 CascadeRisk, помехи 20-40с
- **risk**: Страж выхода (T2+)

### protocol2_route

- **time_sec**: 3
#### window_min

- 2
- 3

- **one_time**: True
- **timer_frozen_inside**: True
- **limit**: 1 раз на миссию
- **outcome**: 50/50 Rescue/Greed


