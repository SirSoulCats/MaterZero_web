import hashlib
import io
import json
import shutil
import sqlite3
import zipfile
from pathlib import Path
import pytest
from PIL import Image
from studio.app import create_app, render_md
from studio.storage import connect,digest,uid,backup
from scripts.migrate import migrate
from scripts.restore import restore

ROOT=Path(__file__).resolve().parents[1]

@pytest.fixture(scope='session')
def baseline(tmp_path_factory):
    root=tmp_path_factory.mktemp('baseline')
    shutil.copytree(ROOT/'originals',root/'originals');shutil.copytree(ROOT/'docs',root/'docs')
    migrate(root);return root

@pytest.fixture
def env(tmp_path,baseline):
    root=tmp_path/'workspace';shutil.copytree(baseline,root)
    app=create_app(root,testing=True);client=app.test_client();client.get('/')
    with client.session_transaction() as s:token=s['csrf']
    return root,app,client,token

def image():
    out=io.BytesIO();Image.new('RGB',(160,100),(55,70,60)).save(out,'PNG');return out.getvalue()

def upload(client,token,links=None,raw=None):
    return client.post('/art/upload',data={'csrf':token,'title':'Проверочный референс','alt':'Тестовое изображение','author':'Тест','license':'Собственное','image':(io.BytesIO(raw or image()),'test.png'),'links':links or []},content_type='multipart/form-data')

def test_import_counts_and_idempotence(env):
    root,app,c,t=env
    with connect(root) as db:
        assert db.execute('select count(*) from documents').fetchone()[0]==67
        assert db.execute("select count(*) from entities where kind='weapon'").fetchone()[0]==40
        assert db.execute("select count(*) from entities where kind='enemy'").fetchone()[0]==45
        assert db.execute('select count(*) from entities').fetchone()[0]==195
    migrate(root)
    with connect(root) as db:assert db.execute('select count(*) from entities').fetchone()[0]==195

def test_originals_are_byte_identical(env):
    root,*_=env
    manifest=json.loads((root/'docs/source-manifest.json').read_text())
    for name,item in manifest.items():
        assert (root/'originals'/name).read_bytes()==(ROOT/'originals'/name).read_bytes()
        assert hashlib.sha256((root/'originals'/name).read_bytes()).hexdigest()==item['sha256']

@pytest.mark.parametrize('path',['/','/documents','/documents/new','/documents/gp-03','/documents/gp-03?edit=1','/objects','/objects?kind=weapon','/objects/new','/art','/locations','/audit','/search?q=Каскад','/print','/api/entities'])
def test_routes(env,path):
    _,_,c,_=env;assert c.get(path).status_code==200

def test_json_content_preserved(env):
    root,*_=env;j=json.loads((root/'originals/addition_v2.5.json').read_text())
    def leaves(o):
        if isinstance(o,dict):
            for v in o.values():yield from leaves(v)
        elif isinstance(o,list):
            for v in o:yield from leaves(v)
        else:yield str(o) if o is not None else '—'
    for key,value in j.items():
        text=(root/'content'/f'json-{key}.md').read_text().replace('\\|','|')
        for leaf in leaves(value):assert leaf in text

def test_all_html_sections_and_catalog_cells_preserved(env):
    from bs4 import BeautifulSoup
    root,*_=env;s=BeautifulSoup((root/'originals/old_gdd_v2.5.html').read_text(),'html.parser')
    for page in s.select('.page'):
        for index,section in enumerate(page.select('.sec'),1):
            text=(root/'content'/f'{page["id"]}-{index:02}.md').read_text()
            plain=BeautifulSoup(str(render_md(text)),'html.parser').get_text(' ',strip=True)
            norm=lambda x:''.join(x.split())
            for cell in section.select('td'):
                val=norm(cell.get_text(' ',strip=True))
                assert val in norm(plain),(page['id'],index,val)

def test_markdown_save_revision_and_conflict(env):
    root,app,c,t=env;old=(root/'content/gp-03.md').read_text();body=old+'\nНовая строка\n'
    data={'csrf':t,'etag':digest(old),'body':body,'note':'Проверка'}
    assert c.post('/documents/gp-03',data=data).status_code==302
    assert (root/'content/gp-03.md').read_text()==body
    with connect(root) as db:assert db.execute('select body from revisions').fetchone()[0]==old
    r=c.post('/documents/gp-03',data=data);assert r.status_code==409
    assert (root/'content/gp-03.md').read_text()==body
    assert 'Новая строка' in c.get('/search?q=Новая').text

def test_external_edit_detected(env):
    root,app,c,t=env;file=root/'content/gp-03.md';old=file.read_text();file.write_text(old+'\nExternal')
    assert c.post('/documents/gp-03',data={'csrf':t,'etag':digest(old),'body':'Wrong'}).status_code==409
    assert file.read_text().endswith('External')

def test_csrf_and_origin(env):
    _,_,c,t=env
    assert c.post('/objects/new',data={'name':'X','kind':'enemy'}).status_code==403
    assert c.post('/objects/new',data={'csrf':t,'name':'X','kind':'enemy'},headers={'Origin':'https://evil.invalid'}).status_code==403

def test_new_document_and_export(env):
    root,app,c,t=env
    r=c.post('/documents/new',data={'csrf':t,'title':'Проба','category':'Новый раздел','body':'# Тест\nСохранить полностью'})
    assert r.status_code==302
    assert 'Сохранить полностью' in c.get(r.location).text
    exported=c.get('/export/markdown');assert exported.status_code==200
    assert 'Сохранить полностью' in exported.data.decode()
    assert 'Нуль-Клинок' in exported.data.decode()
    with connect(root) as db:assert db.execute("select value from meta where key='gdd_version'").fetchone()[0]=='0.7.2'

def test_gallery_many_to_many_and_dedupe(env):
    root,app,c,t=env;ids=[uid('enemy','Глухарь'),uid('location','Прометей')]
    assert upload(c,t,ids).status_code==302
    assert len(c.get('/api/art').json)==1
    assert len(c.get('/api/art?entity='+ids[0]).json)==1
    assert upload(c,t,[uid('location','Рубеж')]).status_code==302
    result=c.get('/api/art').json
    assert len(result)==1 and len(result[0]['links'])==3
    art=result[0];assert c.get('/media/'+art['filename']).status_code==200
    assert c.get('/art/'+art['id']+'/original').data==image()
    with connect(root) as db:assert db.execute('pragma foreign_key_check').fetchall()==[]

def test_invalid_uploads(env):
    _,_,c,t=env
    assert upload(c,t,raw=b'<svg onload=alert(1)>').status_code==400
    assert upload(c,t,links=['not-a-real-object']).status_code==400
    assert c.get('/api/art').json==[]

def test_art_archive_and_relink(env):
    _,_,c,t=env;upload(c,t);art=c.get('/api/art').json[0]
    headers={'X-CSRF-Token':t}
    r=c.post('/api/art/'+art['id'],json={'links':[uid('weapon','AK-MZ «Рабочий»')]},headers=headers);assert r.status_code==200
    assert len(c.get('/api/art').json[0]['links'])==1
    assert c.post('/api/art/'+art['id'],json={'archived':True},headers=headers).status_code==200
    assert c.get('/api/art').json==[]
    assert c.get('/art?archived=1').status_code==200
    assert c.post('/api/art/'+art['id'],json={'archived':False},headers=headers).status_code==200
    assert len(c.get('/api/art').json)==1

def test_entity_rename_keeps_art_links_and_restores(env):
    root,app,c,t=env;id=uid('enemy','Глухарь');upload(c,t,[id])
    with connect(root) as db:e=dict(db.execute('select * from entities where id=?',(id,)).fetchone())
    etag=digest(json.dumps(e,ensure_ascii=False,sort_keys=True))
    r=c.post('/objects/'+id,data={'csrf':t,'etag':etag,'name':'Глухарь — тест','group':e['group_name'],'body':e['body']})
    assert r.status_code==302
    assert c.get('/api/art').json[0]['links'][0]['name']=='Глухарь — тест'
    assert c.post('/objects/'+id,data={'csrf':t,'etag':etag,'name':'wrong','body':'wrong'}).status_code==409
    with connect(root) as db:
        latest=dict(db.execute('select * from entities where id=?',(id,)).fetchone());rev=db.execute('select id from entity_history where entity_id=?',(id,)).fetchone()[0]
    etag=digest(json.dumps(latest,ensure_ascii=False,sort_keys=True))
    assert c.post(f'/objects/{id}/restore/{rev}',data={'csrf':t,'etag':etag}).status_code==302
    assert c.get('/api/art').json[0]['links'][0]['name']=='Глухарь'

def test_boards_save_validate_and_conflict(env):
    root,app,c,t=env;id=uid('location','Прометей');headers={'X-CSRF-Token':t}
    board={'nodes':[{'id':'n1','label':'Вход','type':'entry','x':30,'y':40},{'id':'n2','label':'Цель','type':'goal','x':200,'y':100}],'edges':[{'from':'n1','to':'n2'}]}
    r=c.post('/api/boards/'+id,json={'revision':0,'board':board},headers=headers);assert r.status_code==200 and r.json['revision']==1
    assert c.post('/api/boards/'+id,json={'revision':0,'board':board},headers=headers).status_code==409
    board['nodes'][0]['x']=-100
    assert c.post('/api/boards/'+id,json={'revision':1,'board':board},headers=headers).status_code==400
    with connect(root) as db:
        assert db.execute('select count(*) from board_history').fetchone()[0]==1
        historical=db.execute('select id from board_history').fetchone()[0]
    assert c.get(f'/api/boards/{id}/history/{historical}').json['board']=={'nodes':[],'edges':[]}

def test_xss_and_board_script_escaping(env):
    _,_,c,t=env;safe=str(render_md('<script>alert(1)</script><a href="javascript:alert(2)">bad</a>'))
    assert '<script' not in safe and 'href="javascript:' not in safe
    id=uid('location','Рубеж');payload={'nodes':[{'id':'n1','label':'</script><script>window.hacked=1</script>','type':'note','x':0,'y':0}],'edges':[]}
    assert c.post('/api/boards/'+id,json={'revision':0,'board':payload},headers={'X-CSRF-Token':t}).status_code==200
    text=c.get('/locations?id='+id).text
    assert '</script><script>window.hacked' not in text
    assert '\\u003c/script\\u003e' in text

def test_backup_and_restore(env,tmp_path):
    root,app,c,t=env;upload(c,t,[uid('enemy','Глухарь')]);path=tmp_path/'backup.zip';path.write_bytes(c.get('/export/backup').data)
    with zipfile.ZipFile(path) as z:
        assert 'data/studio.sqlite' in z.namelist()
        assert 'content/gp-03.md' in z.namelist()
        assert 'originals/addition_v2.5.json' in z.namelist()
        assert not any('session.key' in n for n in z.namelist())
    dest=restore(path,tmp_path/'restored')
    app2=create_app(dest,testing=True);client=app2.test_client()
    assert len(client.get('/api/art').json)==1
    assert client.get('/documents/gp-03').status_code==200
    with pytest.raises(ValueError):restore(path,dest)

def test_restore_rejects_traversal(tmp_path):
    path=tmp_path/'evil.zip'
    with zipfile.ZipFile(path,'w') as z:z.writestr('../owned.txt','bad')
    with pytest.raises(ValueError):restore(path,tmp_path/'new')
    assert not (tmp_path/'owned.txt').exists()

def test_document_restore_button_and_api(env):
    root,app,c,t=env;old=(root/'content/gp-03.md').read_text()
    assert c.post('/documents/gp-03',data={'csrf':t,'etag':digest(old),'body':'# Новый текст'}).status_code==302
    with connect(root) as db:rev=db.execute("select id from revisions where doc_id='gp-03'").fetchone()[0]
    page=c.get(f'/revisions/{rev}');assert 'Восстановить эту редакцию' in page.text
    assert c.post(f'/revisions/{rev}/restore',data={'csrf':t,'etag':digest('# Новый текст')}).status_code==302
    assert (root/'content/gp-03.md').read_text()==old

def test_asset_metadata_edit(env):
    _,_,c,t=env;upload(c,t);a=c.get('/api/art').json[0]
    m={'title':'Новое название','alt':'Новое описание','author':'Автор','tags':'Тег','license':'CC0','source_url':'https://example.org/reference'}
    assert c.post('/api/art/'+a['id'],json={'metadata':m},headers={'X-CSRF-Token':t}).status_code==200
    a2=c.get('/api/art').json[0];assert all(a2[k]==v for k,v in m.items())
    m['source_url']='javascript:alert(1)'
    assert c.post('/api/art/'+a['id'],json={'metadata':m},headers={'X-CSRF-Token':t}).status_code==400


def test_removed_research_section_is_not_public(env):
    _, app, client, _ = env
    assert 'research' not in app.view_functions
    assert client.get('/research').status_code == 404
    assert client.get('/research?legacy=1').status_code == 404
    for path in ['/', '/documents', '/audit', '/art', '/locations']:
        page = client.get(path)
        assert page.status_code == 200
        assert 'href="/research"' not in page.text
        assert 'Методология и источники' not in page.text
    assert not (ROOT/'templates/research.html').exists()


def test_spatial_lab_route(env):
    # Этап 1 плана интеграции Spatial Lab (docs/PLAN_spatial_lab.md): статический мост /lab/.
    _, app, client, _ = env
    page = client.get('/lab/')
    assert page.status_code == 200 and b'Spatial Lab' in page.data
    assert page.headers.get('Content-Security-Policy')
    assert client.get('/lab/app.js').status_code == 200
    assert client.get('/lab/geometry.js').status_code == 200
    assert client.get('/lab/missing.js').status_code == 404


def test_clone_migrate_package_and_restore(tmp_path, monkeypatch):
    """Клон с нуля на копии: миграция -> package.py (hotfix) -> storage-backup -> restore в новую папку."""
    from scripts import package as package_module
    ws = tmp_path / 'clone'
    shutil.copytree(ROOT, ws, ignore=shutil.ignore_patterns('.venv', '__pycache__', '.pytest_cache', 'data', 'media', '*.zip'))
    migrate(ws)
    monkeypatch.setattr(package_module, 'ROOT', ws)
    out = tmp_path / 'delivery.zip'
    package_module.package(out)
    with zipfile.ZipFile(out) as z:
        names = z.namelist()
        assert 'MaterZero_Studio/BACKUP.json' in names
        assert 'MaterZero_Studio/data/studio.sqlite' in names
        assert 'MaterZero_Studio/MaterZero_GDD_v0.1.0.md' in names  # снимок старой версии: сборка не падает
        assert json.loads(z.read('MaterZero_Studio/BACKUP.json'))['schema'] == 2
    raw = tmp_path / 'storage-backup.zip'
    raw.write_bytes(backup(ws).getvalue())
    dest = restore(raw, tmp_path / 'restored')
    with connect(dest) as db:
        assert db.execute('select count(*) from documents').fetchone()[0] == 67
        assert db.execute('select count(*) from entities').fetchone()[0] == 195


def test_planner_p0_layers_types_and_ue_export(env):
    """PLAN_2D_PLANNER P0: слои/атрибуты/виды связей, legacy-alias danger/exit, GET + Export → UE5.9."""
    root, app, c, t = env
    loc = uid('location', 'Прометей')
    headers = {'X-CSRF-Token': t}
    board = {
        'scale_cm_per_px': 10,
        'nodes': [
            {'id': 'e1', 'label': 'Вход', 'type': 'entry', 'x': 10, 'y': 100, 'layer': 'Surface'},
            {'id': 't1', 'label': 'Угроза', 'type': 'danger', 'x': 200, 'y': 100, 'layer': 'Surface'},
            {'id': 'g1', 'label': 'Цель', 'type': 'goal', 'x': 400, 'y': 100, 'layer': 'Surface'},
            {'id': 'x1', 'label': 'Эвакуация', 'type': 'exit', 'x': 600, 'y': 100, 'layer': 'Surface'},
            {'id': 'a1', 'label': 'Якорь', 'type': 'anchor', 'x': 220, 'y': 150, 'layer': 'Underground', 'z': -1, 'area_m2': 25},
            {'id': 'l1', 'label': 'Лут', 'type': 'loot', 'x': 400, 'y': 300, 'layer': 'Spawn', 'requires': 'filter'},
        ],
        'edges': [
            {'from': 'e1', 'to': 't1', 'kind': 'primary', 'requires': 'none'},
            {'from': 't1', 'to': 'g1'},
            {'from': 'g1', 'to': 'x1', 'kind': 'primary'},
            {'from': 'e1', 'to': 'g1', 'kind': 'secondary'},
            {'from': 'g1', 'to': 'l1', 'kind': 'conditional', 'requires': 'zenit'},
        ],
    }
    r = c.post('/api/boards/' + loc, json={'revision': 0, 'board': board}, headers=headers)
    assert r.status_code == 200 and r.json['revision'] == 1
    saved = c.get('/api/boards/' + loc).json
    assert saved['revision'] == 1 and saved['board']['scale_cm_per_px'] == 10 and saved['board']['schema'] == 2
    types = {n['id']: n['type'] for n in saved['board']['nodes']}
    assert types['t1'] == 'threat' and types['x1'] == 'extraction'
    anchor = next(n for n in saved['board']['nodes'] if n['id'] == 'a1')
    assert anchor['layer'] == 'Underground' and anchor['z'] == -1 and anchor['area_m2'] == 25
    kinds = {(e['from'], e['to']): (e['kind'], e['requires']) for e in saved['board']['edges']}
    assert kinds[('g1', 'l1')] == ('conditional', 'zenit')
    assert kinds[('t1', 'g1')] == ('primary', 'none')
    bad = json.loads(json.dumps(board)); bad['edges'].append({'from': 'e1', 'to': 'l1', 'kind': 'conditional', 'requires': 'none'})
    assert c.post('/api/boards/' + loc, json={'revision': 1, 'board': bad}, headers=headers).status_code == 400
    bad2 = json.loads(json.dumps(board)); bad2['nodes'][0]['layer'] = 'Space'
    assert c.post('/api/boards/' + loc, json={'revision': 1, 'board': bad2}, headers=headers).status_code == 400
    r = c.post('/api/boards/' + loc + '/export', json={}, headers=headers)
    assert r.status_code == 200 and r.json['schema'] == 2
    assert {'nodes.csv', 'edges.csv', 'pcg_points.csv', 'nav_hints.csv', 'wp_grid.json', 'datalayers.json'} <= set(r.json['files'])
    outdir = root / 'exports' / loc
    schema2 = json.loads((outdir / f'{loc}.schema2.json').read_text())
    assert schema2['schema'] == 2 and schema2['data_layers']['Nav'] == 'DL_NavHints'
    assert next(n for n in schema2['nodes'] if n['id'] == 'e1')['x_m'] == 1.0
    pcg = (outdir / 'pcg_points.csv').read_text()
    assert 'l1' in pcg and 'e1' not in pcg
    wp = json.loads((outdir / 'wp_grid.json').read_text())
    assert wp['cell_size_m'] == 64 and wp['cells']


def test_restore_accepts_package_zip(tmp_path, monkeypatch):
    """restore.py принимает package-ZIP: префикс срезается, код пропускается, данные восстанавливаются."""
    from scripts import package as package_module
    ws = tmp_path / 'clone'
    shutil.copytree(ROOT, ws, ignore=shutil.ignore_patterns('.venv', '__pycache__', '.pytest_cache', 'data', 'media', 'exports', '*.zip'))
    migrate(ws)
    monkeypatch.setattr(package_module, 'ROOT', ws)
    out = tmp_path / 'delivery.zip'
    package_module.package(out)
    dest = restore(out, tmp_path / 'restored-from-package')
    assert (dest / 'run.py').is_file()
    with connect(dest) as db:
        assert db.execute('select count(*) from documents').fetchone()[0] == 67
        assert db.execute('select count(*) from entities').fetchone()[0] == 195
