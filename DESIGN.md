# DESIGN.md — Визуальный язык MATERZERO Studio

> Файл по формулу `DESIGN.md`: токены UI + дизайнерские правила. Агент читает перед любым frontend-кодом.
> Токены извлечены из `web/static/studio.css` (`:root`). Не вводить новые цвета/шрифты без обновления этого файла и CSS одновременно.

## Tokens

### Colors

```yaml
colors:
  bg: "#131514"
  surface: "#191c1a"
  surface-2: "#202421"
  surface-3: "#282d29"
  line: "#343a35"
  control: "#6d776e"
  text: "#ecede7"
  muted: "#a2aba2"
  faint: "#929c93"
  accent: "#d0af7b"
  primary: "{colors.accent}"
  accent-soft: "#302b21"
  danger: "#f09f93"
  green: "#a6c7a9"
  bg-light: "#f2f1eb"
  surface-light: "#faf9f4"
  surface-2-light: "#e9e9e1"
  surface-3-light: "#dedfd5"
  line-light: "#d0d3c8"
  text-light: "#222922"
  muted-light: "#586456"
  faint-light: "#5d685c"
  accent-light: "#795921"
  accent-soft-light: "#ebe0ca"
  danger-light: "#a02f27"
  green-light: "#426c45"
```

**Семантика:**
- **Primary / accent (`#d0af7b`):** янтарь приборов. Единственный цвет действия: primary-кнопки, текущий пункт навигации, фокус. Не использовать как фон больших площадей.
- **Neutral:** бетон от фона (`#131514`) до приподнятых поверхностей (`#282d29`). Границы — `line`, не тени.
- **Text:** три уровня — `text` / `muted` / `faint` (метаданные, счётчики, футер).
- **Danger (`#f09f93`) / Green (`#a6c7a9`):** семантика статуса (ошибки/риск vs успех/хранение), не бренд.
- **Light theme:** тёплый бумажный (`#f2f1eb`), акцент темнеет до `#795921`. Переключение — `data-theme`.

### Typography

```yaml
typography:
  h1: { fontFamily: Inter, Segoe UI, Arial, sans-serif; fontSize: 36px; fontWeight: 600; lineHeight: 1.2; letterSpacing: -1.1px }
  h2: { fontFamily: Inter, Segoe UI, Arial, sans-serif; fontSize: 18px; fontWeight: 600; lineHeight: 1.4; letterSpacing: -0.3px }
  h3: { fontFamily: Inter, Segoe UI, Arial, sans-serif; fontSize: 15px; fontWeight: 600 }
  body: { fontFamily: Inter, Segoe UI, Arial, sans-serif; fontSize: 14px; lineHeight: 1.6 }
  mono: { fontFamily: Cascadia Code, SFMono-Regular, Consolas, monospace; fontSize: 10px; lineHeight: 1.6; letterSpacing: 1.4px }
```

**Правила:** sans (Inter/Segoe/Arial) — весь интерфейс; mono — eyebrow-подписи, бейджи, версии, координаты. Fluid type через `clamp()`, body line-height 1.6. Без веб-шрифтов с CDN — только локальные системные стеки (офлайн).

### Shapes

```yaml
rounded: { sm: 3px, md: 4px, lg: 5px }
spacing: { xs: 8px, sm: 12px, md: 16px, lg: 24px, xl: 40px }
```

Радиусы малые и строгие: кнопки/карточки 5px, бейджи 3px, иконки 4px. Никаких pill-форм, кроме `live-dot`. Иконки навигации — текстовые глифы, не икон-пакеты.

### Motion

```yaml
motion:
  fast: { duration: 120ms, timingFunction: ease-out }
  base: { duration: 200ms, timingFunction: ease-out }
```

Только функциональный motion: hover, focus-visible (2px accent + offset), toast `aria-live="polite"`. Бесконечные анимации, параллакс, scroll-jacking — запрещены. Уважать `prefers-reduced-motion` (MWG Accessibility).

### Components

```yaml
components:
  button-primary:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.bg}"
    rounded: "{rounded.lg}"
    padding: 9px 15px
  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text}"
    rounded: "{rounded.lg}"
    padding: 9px 15px
  card:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text}"
    rounded: "{rounded.lg}"
    padding: 18px 19px
  badge:
    backgroundColor: "{colors.surface-2}"
    textColor: "{colors.muted}"
    rounded: "{rounded.sm}"
    padding: 4px 8px
```

**Компонент-мемори:** Buttons → `web/static/studio.css` (`.button`, `.button.primary`, `.button.small`, `.text-button`, `.icon-button`); min-height 40px (small 34px), border `control`, hover `surface-3`. Cards/Stats → `.stat`, `.stat-grid`. Badges → `.badge`, `.badge.amber`, `.chips`. Forms → `web/static/journal.css` + MWG Forms (нативные контролы, видимые `<label>`, fieldset, `accent-color`). Board → `web/static/board.js` + SVG (узлы с `aria-pressed`). Dialog → нативный `<dialog>`, `closedby="any"`, фокус внутри, Esc.

## Overview

MATERZERO Studio — рабочий инструмент, не лендинг. Холодный индустриальный брутализм: тёмный бетон, приглушённые поверхности, один янтарный акцент. Content-first: документ важнее декора; интерфейс исчезает, остаётся текст, таблицы и схемы.

## Layout

- Sidebar 252px фиксированный + workspace со сдвигом. Топбар 70px. Контент `max-width: 1580px`, паддинги 37–40px.
- Сетка: stat-grid 4 колонки, формы — 2 на десктопе, 1 на мобильном. Брейкпоинты — по контенту.
- Плотность: компактная, но с воздухом. Не «воздушный лендинг».

## Elevation & Depth

Глубина — плоскостями и границами, **не** тенями. Тени запрещены, кроме фокуса/диалогов. Hero-блок — единственный «богатый» элемент.

## Voice & Content Strategy

Тон: сухой, технический, без маркетинга. GDD-текст — канон; UI-текст — инструмент. В интерфейсе нет лора, в GDD нет кнопок. Язык интерфейса — русский; технические идентификаторы — английские.

## Do's and Don'ts

**Do:** использовать только токены; комментировать MWG-гайды в коде; проверять контраст (WCAG AA), forced-colors, print/PDF, клавиатурную навигацию; zero-dependency (без CDN/веб-шрифтов/трекеров).

**Don't:** не вводить градиенты, glassmorphism, тени, pill-кнопки, новые шрифты, икон-пакеты, тёмно-синие/фиолетовые «AI»-градиенты; не делать редизайн при изменении контента; не добавлять volatile Web API без feature-detect и fallback (MWG); не публиковать обсуждения/черновики/матрицы на сайте; не возвращать удалённые страницы.
