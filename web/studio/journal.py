"""Structured, append-only change records shared by audit and public changelog.

No authentication is implied by the declarative initiator field. No game rule or
GDD version is approved automatically by recording an operation.
"""
from contextvars import ContextVar
from datetime import date, datetime, timezone
import re
from urllib.parse import urlsplit

CATEGORIES = ('Добавлено', 'Изменено', 'Удалено', 'Исправлено', 'Баланс', 'Арт', 'Дизайн-решение')
CHANGE_CONTEXT = ContextVar('mz_change_context', default=None)


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec='microseconds')


def valid_date(value):
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value or ''):
        raise ValueError('Дата должна быть в формате ГГГГ-ММ-ДД.')
    try:
        date.fromisoformat(value)
    except ValueError:
        raise ValueError('Указана несуществующая дата.') from None
    return value


def safe_link(value):
    value = str(value or '').strip()
    if not value:
        return ''
    if len(value) > 2000 or any(ord(c) < 32 or c == '\\' for c in value):
        raise ValueError('Недопустимая ссылка.')
    parsed = urlsplit(value)
    if value.startswith('/') and not value.startswith('//'):
        return value
    if parsed.scheme in ('http', 'https') and parsed.netloc:
        return value
    raise ValueError('Используйте внутренний путь или HTTP(S)-ссылку.')


def initialize(c):
    # Additive schema 1 -> 2. Existing content and historical event dates stay intact.
    c.executescript('''
        CREATE TABLE IF NOT EXISTS change_entries(
          id INTEGER PRIMARY KEY,
          event_id INTEGER UNIQUE REFERENCES events(id),
          occurred_on TEXT NOT NULL, recorded_at TEXT NOT NULL,
          version TEXT NOT NULL, category TEXT NOT NULL,
          scope TEXT NOT NULL, summary TEXT NOT NULL, detail TEXT NOT NULL,
          reason TEXT NOT NULL, initiator TEXT NOT NULL,
          discussion_ref TEXT NOT NULL DEFAULT '', discussion_url TEXT NOT NULL DEFAULT '',
          target_url TEXT NOT NULL DEFAULT '', retrospective INTEGER NOT NULL DEFAULT 0,
          needs_context INTEGER NOT NULL DEFAULT 0,
          supersedes INTEGER REFERENCES change_entries(id)
        );
        CREATE INDEX IF NOT EXISTS changes_date ON change_entries(occurred_on DESC, id DESC);
        CREATE INDEX IF NOT EXISTS changes_category ON change_entries(category);
        CREATE TABLE IF NOT EXISTS gdd_versions(
          id INTEGER PRIMARY KEY, version TEXT UNIQUE NOT NULL,
          released_on TEXT NOT NULL, recorded_at TEXT NOT NULL,
          previous_version TEXT NOT NULL, status TEXT NOT NULL,
          reason TEXT NOT NULL, approval_entry_id INTEGER REFERENCES change_entries(id)
        );
    ''')
    if 'record_kind' not in {r[1] for r in c.execute('PRAGMA table_info(change_entries)')}:
        c.execute("ALTER TABLE change_entries ADD COLUMN record_kind TEXT NOT NULL DEFAULT 'operation'")
    existing_version = c.execute("SELECT value FROM meta WHERE key='gdd_version'").fetchone()
    legacy_version = existing_version[0] if existing_version else '2.5'
    rows = c.execute('SELECT * FROM events WHERE id NOT IN (SELECT event_id FROM change_entries WHERE event_id IS NOT NULL) ORDER BY id').fetchall()
    for row in rows:
        add(c, event_id=row['id'], occurred_on=row['created'][:10], version=legacy_version,
            category=category_for(row['action']), scope='История проекта', summary=row['action'],
            detail=row['detail'], reason='Восстановлено из существующего журнала; отдельное основание не было структурировано.',
            initiator='Не установлен по старой записи', discussion_ref='Исходная запись events #' + str(row['id']),
            retrospective=True, needs_context=True, record_kind='retrospective')


def category_for(action):
    if 'арт' in action.casefold():
        return 'Арт'
    if '[Удалено]' in action:
        return 'Удалено'
    if 'создан' in action.casefold() or 'миграция' in action.casefold():
        return 'Добавлено'
    if 'восстанов' in action.casefold():
        return 'Исправлено'
    return 'Изменено'


def add(c, *, summary, category, scope, detail, reason, initiator,
        occurred_on=None, version=None, event_id=None, discussion_ref='',
        discussion_url='', target_url='', retrospective=False, needs_context=False, supersedes=None, record_kind='operation'):
    if category not in CATEGORIES:
        raise ValueError('Неизвестная категория Changelog.')
    if record_kind not in ('curated','operation','retrospective'):raise ValueError('Неизвестный тип записи.')
    values = {'summary': (summary, 300), 'scope': (scope, 200), 'detail': (detail, 20000),
              'reason': (reason, 4000), 'initiator': (initiator, 200)}
    clean = {}
    for key, (value, limit) in values.items():
        value = str(value).strip()
        if not value or len(value) > limit:
            raise ValueError(f'Поле {key}: от 1 до {limit} символов.')
        clean[key] = value
    discussion_ref = str(discussion_ref).strip()
    if len(discussion_ref) > 4000:
        raise ValueError('Описание обсуждения слишком длинное.')
    discussion_url = safe_link(discussion_url)
    target_url = safe_link(target_url)
    created = stamp()
    occurred_on = valid_date(occurred_on or created[:10])
    if version is None:
        row = c.execute("SELECT value FROM meta WHERE key='gdd_version'").fetchone()
        version = row[0] if row else '0.1.0'
    if supersedes is not None and not c.execute('SELECT 1 FROM change_entries WHERE id=?', (supersedes,)).fetchone():
        raise ValueError('Уточняемая запись не найдена.')
    cur = c.execute('''INSERT INTO change_entries(
        event_id,occurred_on,recorded_at,version,category,scope,summary,detail,reason,initiator,
        discussion_ref,discussion_url,target_url,retrospective,needs_context,supersedes,record_kind)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
        (event_id, occurred_on, created, str(version), category, clean['scope'], clean['summary'],
         clean['detail'], clean['reason'], clean['initiator'], discussion_ref, discussion_url,
         target_url, int(retrospective), int(needs_context), supersedes, record_kind))
    return cur.lastrowid


def operation(c, action, detail, **kwargs):
    """Write event and corresponding public record in caller's transaction."""
    context = dict(CHANGE_CONTEXT.get() or {})
    context.update(kwargs)
    created = stamp()
    event_id = c.execute('INSERT INTO events(created,action,detail) VALUES (?,?,?)', (created, action, detail)).lastrowid
    context.setdefault('category', category_for(action))
    context.setdefault('scope', 'Рабочее пространство')
    context.setdefault('reason', 'Операция записана автоматически; отдельное обоснование не передано.')
    context.setdefault('initiator', 'Не указан (служебная операция)')
    context.setdefault('needs_context', context['reason'].startswith('Операция записана автоматически'))
    return add(c, summary=action, detail=detail or action, event_id=event_id, **context)


def filtered(c, args):
    category = str(args.get('category', ''))
    if category and category not in CATEGORIES:
        raise ValueError('Неизвестная категория Changelog.')
    start = str(args.get('from', '')); end = str(args.get('to', ''))
    if start: valid_date(start)
    if end: valid_date(end)
    if start and end and start > end:
        raise ValueError('Начальная дата позже конечной.')
    version = str(args.get('version', ''))[:80]
    q = str(args.get('q', '')).strip()[:200]
    kind=str(args.get('kind',''))
    if kind and kind not in ('curated','operation','retrospective'):raise ValueError('Неизвестный тип записи.')
    sql = 'SELECT * FROM change_entries WHERE 1=1'; params = []
    if kind:sql+=' AND record_kind=?';params.append(kind)
    for expr, value in [('category=?', category), ('occurred_on>=?', start), ('occurred_on<=?', end), ('version=?', version)]:
        if value:
            sql += ' AND ' + expr; params.append(value)
    rows = [dict(r) for r in c.execute(sql + ' ORDER BY occurred_on DESC,id DESC', params)]
    if q:
        rows = [r for r in rows if q.casefold() in ' '.join(str(r[k]) for k in ('summary','detail','scope','reason','initiator','discussion_ref','occurred_on','version')).casefold()]
    return rows


def markdown_export(c):
    lines = ['# Changelog MATERZERO', '', 'Категории адаптированы из Keep a Changelog. Записи не утверждают новые версии автоматически.', '']
    for row in c.execute('SELECT * FROM change_entries ORDER BY occurred_on DESC,id DESC'):
        r = dict(row)
        lines += [f"## [{r['version']}] — {r['occurred_on']} · #{r['id']}", '',
                  f"### [{r['category']}] {r['summary']}", '', r['detail'], '',
                  'Тип записи: ' + {'curated':'Сводка Changelog','operation':'Операция аудита','retrospective':'Восстановленная история'}[r['record_kind']], '',
                  'Область: ' + r['scope'], '', 'Причина: ' + r['reason'], '',
                  'Инициатор: ' + r['initiator'], '',
                  'Обсуждение: ' + (r['discussion_ref'] or 'Не указано / не требовалось'), '',
                  'Записано (UTC): ' + r['recorded_at'], '',
                  'Ретроспективная запись: ' + ('да' if r['retrospective'] else 'нет'), '']
        if r['discussion_url']: lines += ['Ссылка на обсуждение: ' + r['discussion_url'], '']
        if r['target_url']: lines += ['Материал: ' + r['target_url'], '']
        if r['supersedes']: lines += ['Уточняет запись #' + str(r['supersedes']), '']
    return '\n'.join(lines)
