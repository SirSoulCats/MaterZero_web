"""J-A and V-A integration tests. All destructive actions use isolated workspaces."""
import io
import json
import shutil
import sqlite3
import zipfile
from pathlib import Path
import pytest
from studio.app import create_app
from studio.storage import connect, digest, event, init, backup
from studio import journal
from scripts.migrate import migrate
from scripts.restore import restore
from scripts.approve_governance import apply

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def env(tmp_path):
    root = tmp_path / 'workspace'
    shutil.copytree(ROOT/'originals', root/'originals')
    shutil.copytree(ROOT/'docs', root/'docs')
    migrate(root)
    app = create_app(root, testing=True)
    client = app.test_client(); client.get('/')
    with client.session_transaction() as s: token = s['csrf']
    return root, app, client, token


def manual(client, token, **values):
    data = dict(csrf=token, summary='Уточнена цена аптечки', detail='Тестовая правка, не изменение основной базы.',
                reason='Проверка записи баланса', category='Баланс', scope='Медицина', initiator='Автор',
                occurred_on='2026-12-01', discussion_ref='Тестовое основание', target_url='/documents/cat-03')
    data.update(values)
    return client.post('/changelog/new', data=data)


def test_changelog_routes_and_version_export(env):
    root, app, c, t = env
    for path in ['/changelog','/changelog/new','/audit','/export/changelog']:
        assert c.get(path).status_code == 200
    assert 'GDD 0.2.1' in c.get('/').text
    export=c.get('/export/markdown')
    assert 'v0.2.1.md' in export.headers['Content-Disposition']
    assert export.data.decode().startswith('# MATERZERO — GDD v0.2.1')
    assert 'v0.2.1.zip' in c.get('/export/backup').headers['Content-Disposition']
    assert 'legacy' in c.get('/changelog').text.lower()
    assert 'href="/research"' not in c.get('/changelog').text


def test_manual_entry_and_shared_audit(env):
    root, app, c, t = env
    r=manual(c,t)
    assert r.status_code == 302
    assert c.get(r.location).status_code == 200
    assert 'Проверка записи баланса' in c.get('/audit').text
    with connect(root) as db:
        row=db.execute('select * from change_entries order by id desc limit 1').fetchone()
        assert row['category']=='Баланс' and row['version']=='0.2.1'
        assert row['occurred_on']=='2026-12-01' and row['event_id'] is not None
        assert not row['needs_context']
        assert db.execute('select action from events where id=?',(row['event_id'],)).fetchone()[0]==row['summary']


def test_filters_category_date_text_and_version(env):
    root, app, c, t=env
    manual(c,t)
    manual(c,t,summary='Добавлена тестовая карточка',category='Добавлено',occurred_on='2026-11-20')
    page=c.get('/changelog?category='+__import__('urllib.parse',fromlist=['quote']).quote('Баланс')+'&from=2026-12-01&to=2026-12-01&q=АПТЕЧКИ&version=0.2.1')
    assert page.status_code==200
    assert 'Уточнена цена аптечки' in page.text
    assert 'Добавлена тестовая карточка' not in page.text
    assert 'Нет записей по этим условиям' in c.get('/changelog?q=несуществующаяфраза').text
    assert c.get('/changelog?from=2026-02-30').status_code==400
    assert c.get('/changelog?from=2026-12-02&to=2026-12-01').status_code==400
    assert c.get('/changelog?category=NOPE').status_code==400


@pytest.mark.parametrize('value',['javascript:alert(1)','//evil.invalid','/\\evil.invalid','https://example.org/\nx'])
def test_reject_dangerous_links_without_writing(env,value):
    root,app,c,t=env
    with connect(root) as db: before=db.execute('select count(*) from events').fetchone()[0]
    assert manual(c,t,discussion_url=value).status_code==400
    with connect(root) as db: assert db.execute('select count(*) from events').fetchone()[0]==before


def test_corrections_are_new_records(env):
    root,app,c,t=env
    first=manual(c,t); id=int(first.location.rsplit('/',1)[1])
    second=manual(c,t,summary='Уточнение исходной записи',supersedes=str(id))
    assert second.status_code==302
    assert 'Уточнение исходной записи' in c.get(first.location).text
    assert 'Уточнена цена аптечки' in c.get(first.location).text
    with connect(root) as db:
        assert db.execute('select summary from change_entries where id=?',(id,)).fetchone()[0]=='Уточнена цена аптечки'
    assert manual(c,t,supersedes='999999').status_code==400


def test_operation_captures_reason_and_context(env):
    root,app,c,t=env
    old=(root/'content/gp-03.md').read_text()
    r=c.post('/documents/gp-03',data=dict(csrf=t,etag=digest(old),body=old+'\nТест.',
        journal_reason='Объяснить границу тестового сценария',journal_category='Исправлено',
        journal_initiator='Автор',journal_discussion_ref='Локальная проверка'))
    assert r.status_code==302
    with connect(root) as db:
        row=db.execute('select * from change_entries order by id desc limit 1').fetchone()
        assert row['reason']=='Объяснить границу тестового сценария'
        assert row['category']=='Исправлено' and not row['needs_context']
        assert row['target_url']=='/documents/gp-03'
    assert 'Объяснить границу тестового сценария' in c.get('/export/changelog').text


def test_missing_context_is_honest_and_rejected_mutation_has_no_entry(env):
    root,app,c,t=env
    old=(root/'content/gp-03.md').read_text()
    payload=dict(csrf=t,etag=digest(old),body=old+'\nТест.')
    assert c.post('/documents/gp-03',data=payload).status_code==302
    with connect(root) as db:
        assert db.execute('select needs_context from change_entries order by id desc limit 1').fetchone()[0]==1
        n=db.execute('select count(*) from change_entries').fetchone()[0]
    assert c.post('/documents/gp-03',data=payload).status_code==409
    with connect(root) as db: assert db.execute('select count(*) from change_entries').fetchone()[0]==n


def test_invalid_context_rejected_before_markdown_mutation(env):
    root,app,c,t=env
    old=(root/'content/gp-03.md').read_text()
    for fields in [dict(journal_reason='x'*4001),dict(journal_category='NOPE'),dict(note='x'*4001),dict(journal_discussion_url='javascript:bad')]:
        r=c.post('/documents/gp-03',data=dict(csrf=t,etag=digest(old),body='Should not write',**fields))
        assert r.status_code==400
        assert (root/'content/gp-03.md').read_text()==old


def test_schema1_backfill_is_idempotent_and_preserves_legacy(env):
    root,app,c,t=env
    before=(root/'content/gp-03.md').read_bytes()
    with connect(root) as db:
        db.execute('drop table gdd_versions');db.execute('drop table change_entries')
        db.execute("update meta set value='1' where key='schema_version'")
        db.execute("update meta set value='2.5' where key='gdd_version'")
    init(root);init(root)
    with connect(root) as db:
        assert db.execute("select value from meta where key='gdd_version'").fetchone()[0]=='2.5'
        assert db.execute("select value from meta where key='schema_version'").fetchone()[0]=='2'
        assert db.execute('select count(*) from change_entries').fetchone()[0]==db.execute('select count(*) from events').fetchone()[0]
        assert db.execute('select min(retrospective) from change_entries').fetchone()[0]==1
    assert (root/'content/gp-03.md').read_bytes()==before


def test_explicit_approval_once(env):
    root,app,c,t=env
    with connect(root) as db: db.execute("update meta set value='2.5' where key='gdd_version'")
    id=apply(root);assert apply(root)==id
    with connect(root) as db:
        assert db.execute('select count(*) from gdd_versions').fetchone()[0]==1
        assert db.execute('select previous_version from gdd_versions').fetchone()[0]=='legacy 2.5'
        assert db.execute('select approval_entry_id from gdd_versions').fetchone()[0]==id
    assert 'D01' in c.get(f'/changelog/entries/{id}').text
    assert 'legacy 2.5' in c.get('/audit').text


def test_restore_schema2_retains_journal_and_approval(env,tmp_path):
    root,app,c,t=env
    with connect(root) as db: db.execute("update meta set value='2.5' where key='gdd_version'")
    id=apply(root);manual(c,t)
    file=tmp_path/'backup.zip';file.write_bytes(backup(root).getvalue())
    with zipfile.ZipFile(file) as z:
        assert json.loads(z.read('BACKUP.json'))['schema']==2
        assert 'CHANGELOG.md' in z.namelist()
    dest=restore(file,tmp_path/'restored')
    restored=create_app(dest,testing=True).test_client()
    assert restored.get('/changelog/entries/'+str(id)).status_code==200
    assert 'Уточнена цена аптечки' in restored.get('/changelog').text


def test_restore_old_schema1_backup(env,tmp_path):
    root,app,c,t=env
    raw=backup(root).getvalue();dbfile=tmp_path/'old.sqlite'
    with zipfile.ZipFile(io.BytesIO(raw)) as z: dbfile.write_bytes(z.read('data/studio.sqlite'))
    with sqlite3.connect(dbfile) as db:
        db.execute('drop table gdd_versions');db.execute('drop table change_entries')
        db.execute("update meta set value='1' where key='schema_version'")
        db.execute("update meta set value='2.5' where key='gdd_version'")
    archive=tmp_path/'old-backup.zip'
    with zipfile.ZipFile(io.BytesIO(raw)) as src,zipfile.ZipFile(archive,'w') as out:
        for name in src.namelist():
            if name=='data/studio.sqlite': data=dbfile.read_bytes()
            elif name=='BACKUP.json': data=json.dumps({'schema':1}).encode()
            else:data=src.read(name)
            out.writestr(name,data)
    dest=restore(archive,tmp_path/'legacy-restored')
    restored=create_app(dest,testing=True).test_client()
    assert restored.get('/changelog').status_code==200
    with connect(dest) as db:
        assert db.execute("select value from meta where key='gdd_version'").fetchone()[0]=='2.5'
        assert db.execute("select value from meta where key='schema_version'").fetchone()[0]=='2'


def test_journal_csrf_and_no_html_execution(env):
    root,app,c,t=env
    assert c.post('/changelog/new',data={'summary':'No CSRF'}).status_code==403
    r=manual(c,t,summary='<script>alert(1)</script>')
    assert r.status_code==302
    page=c.get(r.location).text
    assert '<script>alert(1)</script>' not in page
    assert '&lt;script&gt;' in page


def test_curated_changelog_is_not_operation_stream(env):
    root,app,c,t=env
    with connect(root) as db:
        event(db,'Тестовая операция сохранения','Только аудит',reason='Тест различия представлений')
    manual(c,t)
    assert 'Тестовая операция сохранения' not in c.get('/changelog').text
    assert 'Уточнена цена аптечки' in c.get('/changelog').text
    assert 'Тестовая операция сохранения' in c.get('/changelog?kind=operation').text
    assert 'Уточнена цена аптечки' not in c.get('/changelog?kind=operation').text
    assert 'Тестовая операция сохранения' in c.get('/audit').text
    assert c.get('/changelog?kind=invalid').status_code==400


def test_context_does_not_leak_between_requests(env):
    root,app,c,t=env
    old=(root/'content/gp-03.md').read_text()
    c.post('/documents/gp-03',data=dict(csrf=t,etag=digest(old),body=old+'\nOne',journal_reason='Уникальное основание'))
    old=(root/'content/gp-03.md').read_text()
    c.post('/documents/gp-03',data=dict(csrf=t,etag=digest(old),body=old+'\nTwo'))
    with connect(root) as db:
        rows=db.execute('select reason,needs_context from change_entries order by id desc limit 2').fetchall()
        assert rows[0]['needs_context']==1
        assert rows[1]['reason']=='Уникальное основание'
