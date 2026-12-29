# Технические требования

> Перенесено из HTML v2.5. Числа и формулировки не переутверждены.

Статус: **🟡 Черновик**

Матрица готовности: см. `aud-04` (дизайн/прототип/плейтест/производство).

Обновлено: **v2.5**

| Параметр | MVP/VS | Полная игра |
| --- | --- | --- |
| Движок | Unreal Engine 5.9 | Unreal Engine 5.9 |
| Графика | Low-poly / Stylized 3D | Stylized 3D |
| Сеть | Listen Server + EOS, сервер-авторитетно | Dedicated (post-MVP) |
| Сейвы | PersistentSnapshot; сериализация только в Рубеже (State Manager) | Только Рубеж |

> **Решение автора 2026-12-29 (D-UE59 + Q4, MINOR 0.8.0):** UE5.9 — канон. Единый авторитетный State Manager сессии (Listen Server) владеет состоянием рейда/контракта/Каскада; checkpoint пишет PersistentSnapshot, Хроноякорь — откат к снапшоту, чип ОКО — реплицируемый флаг снапшота, save — сериализация снапшота в Рубеже. Целевые железо/FPS в таблицах ниже — гипотезы, не подтверждены профилированием сборки и Steam Deck.

#### Целевые платформы

| Профиль | CPU | GPU | RAM | Цель |
| --- | --- | --- | --- | --- |
| Минимум | i5-8400 / R5 2600 | GTX 1060 6GB | 16 GB | 1080p Low, 30–45 FPS |
| Рекомендуемый | i7-10700 / R7 3700X | RTX 3070 | 32 GB | 1440p High, 60 FPS |
| Ультра | i9-12900K / R9 5900X | RTX 4080 | 64 GB | 4K Ultra, 60 FPS |

SSD обязателен.

#### DataTables (для реализации)

AmmoTypes, ArmorMaterials, PlateSKUs, Weapons, Attachments, Anomalies, CascadeParams, ZenitPerks, SZ, CityItems, TraderRotations, PriceMultipliers, LootTables, LootByBiome, ContainerSpawns, MissionConfigs, BalanceTuning.json

#### Debug HUD

CascadeRisk, EB/LB, DATA, SZ, Sanity, DIRT/COND
