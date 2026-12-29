# AGENTS.md — Студия (каталог `web/`)

> Файл по формуле `AGENTS.md` для подкаталога. Правила работы внутри Studio.
> Читай корневой `AGENTS.md` и `DESIGN.md` в первую очередь; этот файл — под-специфика.

## 1. Что это

MATERZERO Studio — локальный веб-инструмент для хранения и версионирования GDD.
Стек: **Python 3.11+ / Flask / Jinja / Waitress / SQLite**. Markdown на диске, журнал J-A (append-only).
Frontend: **Modern Web Guidance 1.0**, zero-dependency (без CDN, веб-шрифтов, икон-пакетов, полифиллов).

## 2. Структура каталога

- `web/content/*.md` — 74 документа GDD 0.7.2 (**канон**, не трогать без Level 2).
- `web/templates/` — Jinja-шаблоны (`base.html` и др.).
- `web/static/` — CSS/JS (`studio.css`, `journal.css`, `board.js`).
- `web/docs/` — регламенты, ТЗ, черновики (`WORKING_AGREEMENT.md`, `AUDIT.md`, `PLAN_2D_PLANNER.md`, `OPEN_QUESTIONS_DRAFT.md`).
- `web/studio/` — Flask-приложение (`app.py`, модели, миграции).
- `web/exports/` — текстовые выгрузки планировщика (JSON/CSV). **Генерируются при экспорте**, в Git автоматически не коммитятся; рабочие данные Studio — через backup ZIP.

## 3. Точные команды

```bash
cd web
python -m pip install -r requirements.txt
python run.py                       # Studio на http://127.0.0.1:8000
pytest -q                            # тесты Studio
```

## 4. Правила frontend (MWG 1.0)

- **Токены:** UI только по `DESIGN.md` / CSS-переменным в `:root`. Сырой hex вне `:root` — баг.
- **Доступность:** landmarks, skip-link, focus-visible, forced-colors, print/PDF, клавиатура, mobile-стек.
- **Не заявлять** WCAG/Lighthouse/CWV без реального замера.
- **Zero-dependency:** без CDN, веб-шрифтов, икон-пакетов, полифиллов. Volatile Web API — с feature-detect + fallback (MWG).
- **Комментарий в коде:** указывать конкретный MWG-гайд (например, `/* MWG accessibility/accessibility#landmarks */`).
- **Не публиковать** обсуждения/черновики/матрицы. Не возвращать удалённые страницы.

## 5. 2D-планировщик (вместо 3D)

`web/static/board.js` (SVG) — 2D-планировщик локаций для UE5.9. Спецификация: `web/docs/PLAN_2D_PLANNER.md`.
- Слои: Surface / Underground / Iznanka / Spawn / Nav / Meta → UE5.9 **Data Layers**.
- Метрика: метры (1px = N см), сетка 1м/5м, высоты/этажи как атрибуты.
- Типы узлов: entry/goal/extraction/threat/loot/anomaly/anchor/cover/npc/note.
- Проверка связности Каскада (без софтлоков) → подсветка + список проблем.
- Экспорт: JSON schema:2 + CSV/DataTable + World Partition + Data Layers + PCG + nav-hints → `web/exports/`.
- **Не обещать:** движковый navmesh, heatmap, автосейв, 3D-геометрию.
- Лимиты 200 узлов / 500 связей — пересмотреть с обоснованием, не молча.
- Демо-схема — явно «ДЕМО, не канон».

## 6. Данные и тесты (безопасность)

- **Тесты с записью** (создание/удаление/модификация БД) — **только на копиях**.
- **До изменений данных** — backup (`scripts/package.py`).
- **Восстановление** — в новую папку (не на места).
- **Не коммитить** БД (`*.db`/`*.sqlite3`), медиа, QA-копии, ZIP.
- `session.key` — не трогать.

## 7. Что можно / нельзя

**Можно (Level 1, автопилот):** код сайта, багфиксы, 2D-планировщик, тесты, процессная документация, `[hotfix]`.
**Только после одобрения (Level 2):** любые изменения канона GDD (`web/content/*.md`, баланс, лор, сюжет, числа, scope).