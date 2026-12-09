"""File-backed documents; SQLite metadata, relationships and immutable revisions."""
import hashlib
import io
import json
import os
import sqlite3
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from filelock import FileLock
from . import journal

APP_VERSION = '0.1.0'
SCHEMA_VERSION = 2
GDD_VERSION = '0.2.1'
KINDS = {'enemy':'Бестиарий','weapon':'Оружие','character':'Персонажи','location':'Локации','attachment':'Модули','medicine':'Медицина','artifact':'Артефакты','component':'Компоненты','perk':'Перки','anomaly':'Аномалии','custom':'Другое'}

def now(): return datetime.now(timezone.utc).isoformat(timespec='microseconds')
def digest(text): return hashlib.sha256(text.encode('utf-8')).hexdigest()
def uid(kind, name): return kind + '-' + digest(name)[:12]
def atomic(path, text):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent, suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='') as f:
            f.write(text); f.flush(); os.fsync(f.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp): os.unlink(temp)

def connect(root):
    c = sqlite3.connect(Path(root)/'data/studio.sqlite', timeout=20)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')
    return c

def init(root):
    root = Path(root)
    for p in ['data','content','media','originals']: (root/p).mkdir(parents=True, exist_ok=True)
    with FileLock(str(root/'data/write.lock')), connect(root) as c:
        if c.execute("SELECT 1 FROM sqlite_master WHERE name='meta'").fetchone():
            row=c.execute("SELECT value FROM meta WHERE key='schema_version'").fetchone()
            if row and row[0] not in ('1','2'):raise ValueError('Неподдерживаемая схема базы; миграция не выполнялась.')
        c.executescript('''
        CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS documents(id TEXT PRIMARY KEY,title TEXT NOT NULL,category TEXT NOT NULL,path TEXT UNIQUE NOT NULL,source TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'Импорт',updated TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS revisions(id INTEGER PRIMARY KEY,doc_id TEXT NOT NULL REFERENCES documents(id),body TEXT NOT NULL,created TEXT NOT NULL,note TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS entities(id TEXT PRIMARY KEY,kind TEXT NOT NULL,name TEXT NOT NULL,group_name TEXT NOT NULL DEFAULT '',body TEXT NOT NULL,source TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'Импорт',updated TEXT NOT NULL, UNIQUE(kind,name));
        CREATE TABLE IF NOT EXISTS assets(id TEXT PRIMARY KEY,sha TEXT UNIQUE NOT NULL,filename TEXT NOT NULL,original_name TEXT NOT NULL,title TEXT NOT NULL,alt TEXT NOT NULL,author TEXT NOT NULL DEFAULT '',license TEXT NOT NULL DEFAULT '',source_url TEXT NOT NULL DEFAULT '',tags TEXT NOT NULL DEFAULT '',width INTEGER NOT NULL,height INTEGER NOT NULL,created TEXT NOT NULL,archived INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS asset_links(asset_id TEXT NOT NULL REFERENCES assets(id),entity_id TEXT NOT NULL REFERENCES entities(id),position INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(asset_id,entity_id));
        CREATE TABLE IF NOT EXISTS boards(entity_id TEXT PRIMARY KEY REFERENCES entities(id),payload TEXT NOT NULL,revision INTEGER NOT NULL DEFAULT 0,updated TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS board_history(id INTEGER PRIMARY KEY,entity_id TEXT NOT NULL REFERENCES entities(id),payload TEXT NOT NULL,created TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS entity_history(id INTEGER PRIMARY KEY,entity_id TEXT NOT NULL REFERENCES entities(id),payload TEXT NOT NULL,created TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,created TEXT NOT NULL,action TEXT NOT NULL,detail TEXT NOT NULL);
        ''')
        c.execute('INSERT OR IGNORE INTO meta VALUES (?,?)', ('gdd_version',GDD_VERSION))
        journal.initialize(c)
        c.execute("INSERT INTO meta VALUES ('schema_version',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (str(SCHEMA_VERSION),))

def event(c, action, detail, **metadata):return journal.operation(c,action,detail,**metadata)

def document_body(root, d): return (Path(root)/d['path']).read_text(encoding='utf-8')

def save_document(root, doc_id, body, expected, note):
    if len(note)>4000:raise ValueError('Комментарий к правке: максимум 4000 символов.')
    if len(body)>2_000_000: raise ValueError('Документ слишком большой (максимум 2 млн символов).')
    with FileLock(str(Path(root)/'data/write.lock')):
        with connect(root) as c:
            d = c.execute('SELECT * FROM documents WHERE id=?',(doc_id,)).fetchone()
            if not d: raise ValueError('Документ не найден.')
            old = document_body(root,d)
            if digest(old)!=expected: raise Conflict('Документ изменён в другом окне или на диске. Скопируйте свой текст и обновите страницу.')
            c.execute('INSERT INTO revisions(doc_id,body,created,note) VALUES (?,?,?,?)',(doc_id,old,now(),note or 'До сохранения'))
            c.commit()  # Durable prior text before replacing the Markdown file.
            atomic(Path(root)/d['path'],body)
            c.execute('UPDATE documents SET updated=? WHERE id=?',(now(),doc_id))
            event(c,'Документ сохранён',d['title'],target_url='/documents/'+doc_id,**({'reason':note,'needs_context':False} if note else {}))

class Conflict(ValueError): pass

def backup(root):
    root=Path(root); stream=io.BytesIO()
    with FileLock(str(root/'data/write.lock')):
        with tempfile.TemporaryDirectory() as temp:
            target=Path(temp)/'studio.sqlite'
            with connect(root) as src, sqlite3.connect(target) as dest: src.backup(dest)
            with zipfile.ZipFile(stream,'w',zipfile.ZIP_DEFLATED) as z:
                z.write(target,'data/studio.sqlite')
                for folder in ['content','originals','media','docs']:
                    for p in sorted((root/folder).rglob('*')):
                        if p.is_file(): z.write(p,p.relative_to(root).as_posix())
                with connect(root) as metadata:
                    values=dict(metadata.execute('SELECT key,value FROM meta'))
                z.writestr('CHANGELOG.md',_journal_snapshot(root))
                z.writestr('BACKUP.json',json.dumps({'schema':int(values['schema_version']),'gdd':values['gdd_version'],'app':APP_VERSION,'created':now()},ensure_ascii=False))
    stream.seek(0); return stream


def _journal_snapshot(root):
    with connect(root) as c:return journal.markdown_export(c)
