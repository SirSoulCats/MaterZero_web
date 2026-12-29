import csv
import io
import json
import os
import re
import secrets
import warnings
from pathlib import Path
from urllib.parse import urlparse
from functools import wraps
import bleach
import markdown
from flask import Flask, abort, flash, g, jsonify, redirect, render_template, request, send_file, send_from_directory, session, url_for
from markupsafe import Markup
from PIL import Image, ImageOps, UnidentifiedImageError
from filelock import FileLock
from werkzeug.exceptions import HTTPException
from .storage import *
from . import journal

TAGS=set(bleach.sanitizer.ALLOWED_TAGS)|{'p','h1','h2','h3','h4','h5','h6','pre','hr','br','table','thead','tbody','tr','td','th','div','span','details','summary'}
def render_md(text):
    # External images/HTML scripts are deliberately not permitted in document prose.
    return Markup(bleach.clean(markdown.markdown(text,extensions=['tables','fenced_code','sane_lists']),tags=TAGS,attributes={'a':['href','title'],'th':['align'],'td':['align']},protocols=['http','https','mailto'],strip=True))

def create_app(root=None,testing=False):
    code=Path(__file__).resolve().parents[1]; root=Path(root or os.environ.get('MZ_WORKSPACE',code)).resolve()
    init(root)
    secret=root/'data/session.key'
    with FileLock(str(root/'data/write.lock')):
        if not secret.exists(): atomic(secret,secrets.token_hex(32))
    app=Flask(__name__,template_folder=str(code/'templates'),static_folder=str(code/'static'))
    app.config.update(SECRET_KEY=secret.read_text(),MAX_CONTENT_LENGTH=18*1024*1024,TESTING=testing,SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Strict')
    app.config['WORKSPACE']=root
    app.jinja_env.filters['md']=render_md
    app.jinja_env.filters['kind_label']=lambda x:KINDS.get(x,x)
    def db():return connect(root)
    def get_entity(id):
        with db() as c:e=c.execute('SELECT * FROM entities WHERE id=?',(id,)).fetchone()
        if not e:abort(404)
        return e
    def assets(entity_id=None,include_archived=False):
        with db() as c:
            sql='SELECT DISTINCT a.* FROM assets a'; args=[]
            if entity_id:sql+=' JOIN asset_links l ON l.asset_id=a.id WHERE l.entity_id=?';args=[entity_id]
            else:sql+=' WHERE 1=1'
            if not include_archived:sql+=' AND a.archived=0'
            sql+=' ORDER BY a.created DESC'
            items=[dict(r) for r in c.execute(sql,args)]
            for a in items:a['links']=[dict(r) for r in c.execute('SELECT e.id,e.name,e.kind FROM entities e JOIN asset_links l ON l.entity_id=e.id WHERE l.asset_id=? ORDER BY e.name',(a['id'],))]
        return items
    @app.before_request
    def protect():
        payload=request.get_json(silent=True) if request.is_json else request.form
        context=payload.get('journal',{}) if request.is_json and isinstance(payload,dict) else payload
        if not isinstance(context,dict) and not hasattr(context,'get'):context={}
        meta={'initiator':'Автор (локальный редактор; личность не проверена)', 'scope':{'document':'Документация','document_new':'Документация','entity':'Реестр объектов','entity_new':'Реестр объектов','board_save':'Схемы локаций','upload':'Арт-библиотека','art_update':'Арт-библиотека'}.get(request.endpoint,'Рабочее пространство')}
        reason=str(context.get('journal_reason','')).strip()
        if len(reason)>4000:raise ValueError('Обоснование: максимум 4000 символов.')
        if reason:meta.update(reason=reason,needs_context=False)
        category=context.get('journal_category','')
        if category:
            if category not in journal.CATEGORIES:raise ValueError('Неизвестная категория Changelog.')
            meta['category']=category
        initiator=context.get('journal_initiator','')
        if initiator:
            if initiator not in ('Автор','Агент'):raise ValueError('Неизвестный инициатор.')
            meta['initiator']=initiator+' (указан отправителем, без проверки личности)'
        for key in ('discussion_ref','discussion_url'):
            if context.get('journal_'+key):
                value=str(context['journal_'+key]).strip()
                if key=='discussion_url':value=journal.safe_link(value)
                elif len(value)>4000:raise ValueError('Контекст обсуждения: максимум 4000 символов.')
                meta[key]=value
        g.journal_token=journal.CHANGE_CONTEXT.set(meta)
        if 'csrf' not in session:session['csrf']=secrets.token_urlsafe(32)
        if request.method in ('POST','PUT','PATCH','DELETE'):
            token=request.headers.get('X-CSRF-Token') or request.form.get('csrf','')
            if not secrets.compare_digest(token,session['csrf']):abort(403,description='Проверка безопасности не пройдена. Обновите страницу и повторите.')
            origin=request.headers.get('Origin')
            if origin and urlparse(origin).netloc!=request.host:abort(403)
    @app.teardown_request
    def clear_journal_context(error):
        token=g.pop('journal_token',None)
        if token is not None:journal.CHANGE_CONTEXT.reset(token)
    @app.after_request
    def headers(r):
        r.headers['X-Content-Type-Options']='nosniff'
        r.headers['Referrer-Policy']='same-origin'
        r.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob: data:; connect-src 'self'; font-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'"
        if not request.path.startswith(('/static/','/media/')):r.headers['Cache-Control']='no-store'
        return r
    @app.context_processor
    def common():
        with db() as c:
            v=c.execute("SELECT value FROM meta WHERE key='gdd_version'").fetchone()[0]
            cats=[dict(r) for r in c.execute('SELECT category,count(*) n FROM documents GROUP BY category ORDER BY min(rowid)')]
        return {'version':v,'app_version':APP_VERSION,'kinds':KINDS,'categories':cats,'csrf':session.get('csrf',''),'active':request.endpoint,'schema_version':SCHEMA_VERSION,'change_categories':journal.CATEGORIES}
    @app.errorhandler(ValueError)
    def value_error(e):
        status=409 if isinstance(e,Conflict) else 400
        if request.is_json or request.path.startswith('/api/'):return jsonify(error=str(e)),status
        return render_template('error.html',message=str(e),code=status),status
    @app.errorhandler(HTTPException)
    def http_error(e):
        if request.path.startswith('/api/'):return jsonify(error=e.description),e.code
        return render_template('error.html',message=e.description,code=e.code),e.code
    @app.get('/')
    def home():
        with db() as c:
            counts={k:c.execute(f'SELECT count(*) FROM {k}').fetchone()[0] for k in ['documents','entities','assets']}
            recent=c.execute('SELECT * FROM events ORDER BY id DESC LIMIT 4').fetchall()
            featured=c.execute("SELECT * FROM documents WHERE id IN ('ov-01','gp-03','nar-04','tech-02') ORDER BY id").fetchall()
            kind_counts=dict(c.execute('SELECT kind,count(*) FROM entities GROUP BY kind').fetchall())
        return render_template('home.html',counts=counts,recent=recent,featured=featured,kind_counts=kind_counts,art=assets()[:3])
    @app.get('/documents')
    def documents():
        cat=request.args.get('category','');q=request.args.get('q','').strip()
        with db() as c:rows=c.execute('SELECT * FROM documents ORDER BY rowid').fetchall()
        docs=[dict(d) for d in rows if (not cat or d['category']==cat) and (not q or q.casefold() in (d['title']+' '+document_body(root,d)).casefold())]
        return render_template('documents.html',documents=docs,category=cat,q=q)
    @app.route('/documents/new',methods=['GET','POST'])
    def document_new():
        if request.method=='POST':
            title=request.form.get('title','').strip();category=request.form.get('category','').strip()
            if not 1<=len(title)<=200 or not 1<=len(category)<=100:raise ValueError('Укажите название до 200 и раздел до 100 символов.')
            body=request.form.get('body','');id='doc-'+secrets.token_hex(8);path='content/'+id+'.md'
            if len(body)>2_000_000:raise ValueError('Документ слишком большой.')
            with FileLock(str(root/'data/write.lock')),db() as c:
                atomic(root/path,body)
                c.execute('INSERT INTO documents VALUES (?,?,?,?,?,?,?)',(id,title,category,path,'Авторская запись','Черновик',now()))
                event(c,'Документ создан',title,target_url='/documents/'+id)
            return redirect(url_for('document',id=id))
        return render_template('document_new.html')
    @app.route('/documents/<id>',methods=['GET','POST'])
    def document(id):
        with db() as c:d=c.execute('SELECT * FROM documents WHERE id=?',(id,)).fetchone()
        if not d:abort(404)
        if request.method=='POST':
            save_document(root,id,request.form['body'],request.form['etag'],request.form.get('note',''))
            flash('Документ сохранён. Предыдущая редакция доступна в истории.');return redirect(url_for('document',id=id))
        body=document_body(root,d)
        with db() as c:history=c.execute('SELECT id,created,note FROM revisions WHERE doc_id=? ORDER BY id DESC',(id,)).fetchall()
        return render_template('document.html',doc=d,body=body,etag=digest(body),history=history,edit=request.args.get('edit')=='1')
    @app.get('/revisions/<int:id>')
    def revision(id):
        with db() as c:r=c.execute('SELECT r.*,d.title,d.path FROM revisions r JOIN documents d ON d.id=r.doc_id WHERE r.id=?',(id,)).fetchone()
        if not r:abort(404)
        return render_template('revision.html',revision=r,current_etag=digest(document_body(root,r)))
    @app.post('/revisions/<int:id>/restore')
    def revision_restore(id):
        with db() as c:r=c.execute('SELECT * FROM revisions WHERE id=?',(id,)).fetchone()
        if not r:abort(404)
        save_document(root,r['doc_id'],r['body'],request.form['etag'],f'Перед восстановлением редакции {id}')
        flash('Редакция восстановлена; текущий текст также сохранён в истории.');return redirect(url_for('document',id=r['doc_id']))
    @app.get('/objects')
    def objects():
        kind=request.args.get('kind','enemy');q=request.args.get('q','').strip()
        with db() as c:
            es=c.execute('SELECT e.*,count(a.id) art_count FROM entities e LEFT JOIN asset_links l ON l.entity_id=e.id LEFT JOIN assets a ON a.id=l.asset_id AND a.archived=0 WHERE e.kind=? GROUP BY e.id ORDER BY e.rowid',(kind,)).fetchall()
        es=[e for e in es if not q or q.casefold() in (e['name']+' '+e['body']+' '+e['group_name']).casefold()]
        return render_template('objects.html',entities=es,kind=kind,q=q)
    @app.route('/objects/new',methods=['GET','POST'])
    def entity_new():
        if request.method=='POST':
            kind=request.form['kind'];name=request.form['name'].strip()
            if kind not in KINDS or not name or len(name)>200:raise ValueError('Проверьте тип и название объекта (1–200 символов).')
            id=kind+'-'+secrets.token_hex(8)
            with FileLock(str(root/'data/write.lock')),db() as c:
                if c.execute('SELECT id FROM entities WHERE kind=? AND name=?',(kind,name)).fetchone():raise ValueError('Объект с таким названием уже есть.')
                c.execute('INSERT INTO entities VALUES (?,?,?,?,?,?,?,?)',(id,kind,name,request.form.get('group',''),request.form.get('body',''),'Авторская запись','Черновик',now()))
                event(c,'Объект создан',name,target_url='/objects/'+id)
            return redirect(url_for('entity',id=id))
        return render_template('entity_edit.html',entity=None,etag='',kind=request.args.get('kind','custom'))
    @app.route('/objects/<id>',methods=['GET','POST'])
    def entity(id):
        e=get_entity(id)
        if request.method=='POST':
            with FileLock(str(root/'data/write.lock')),db() as c:
                current=c.execute('SELECT * FROM entities WHERE id=?',(id,)).fetchone()
                expected=digest(json.dumps(dict(current),ensure_ascii=False,sort_keys=True))
                if request.form['etag']!=expected:raise Conflict('Объект изменился. Скопируйте правки и обновите страницу.')
                name=request.form['name'].strip()
                if not name or len(name)>200:raise ValueError('Название должно содержать от 1 до 200 символов.')
                if c.execute('SELECT id FROM entities WHERE kind=? AND name=? AND id<>?',(e['kind'],name,id)).fetchone():raise ValueError('Такое название уже занято.')
                c.execute('INSERT INTO entity_history(entity_id,payload,created) VALUES (?,?,?)',(id,json.dumps(dict(current),ensure_ascii=False),now()))
                c.execute('UPDATE entities SET name=?,group_name=?,body=?,updated=? WHERE id=?',(name,request.form.get('group',''),request.form['body'],now(),id))
                event(c,'Объект сохранён',name,target_url='/objects/'+id)
            flash('Карточка сохранена. ID и связи с артами не изменились.');return redirect(url_for('entity',id=id))
        etag=digest(json.dumps(dict(e),ensure_ascii=False,sort_keys=True))
        if request.args.get('edit')=='1':return render_template('entity_edit.html',entity=e,etag=etag,kind=e['kind'])
        with db() as c:
            revisions=c.execute('SELECT id,created,payload FROM entity_history WHERE entity_id=? ORDER BY id DESC',(id,)).fetchall()
        return render_template('entity.html',entity=e,art=assets(id),etag=etag,revisions=revisions)
    @app.post('/objects/<id>/restore/<int:revision>')
    def entity_restore(id,revision):
        with FileLock(str(root/'data/write.lock')),db() as c:
            e=c.execute('SELECT * FROM entities WHERE id=?',(id,)).fetchone()
            r=c.execute('SELECT * FROM entity_history WHERE id=? AND entity_id=?',(revision,id)).fetchone()
            if not e or not r:abort(404)
            if digest(json.dumps(dict(e),ensure_ascii=False,sort_keys=True))!=request.form['etag']:raise Conflict('Объект изменился. Обновите страницу.')
            old=json.loads(r['payload'])
            if c.execute('SELECT id FROM entities WHERE kind=? AND name=? AND id<>?',(e['kind'],old['name'],id)).fetchone():raise ValueError('Название из старой редакции уже занято.')
            c.execute('INSERT INTO entity_history(entity_id,payload,created) VALUES (?,?,?)',(id,json.dumps(dict(e),ensure_ascii=False),now()))
            c.execute('UPDATE entities SET name=?,group_name=?,body=?,updated=? WHERE id=?',(old['name'],old['group_name'],old['body'],now(),id))
            event(c,'Карточка восстановлена',old['name'],target_url='/objects/'+id)
        return redirect(url_for('entity',id=id))
    @app.get('/art')
    def gallery():
        entity_id=request.args.get('entity','');q=request.args.get('q','').casefold();archive=request.args.get('archived')=='1'
        arts=assets(entity_id or None,archive)
        if archive:arts=[a for a in arts if a['archived']]
        if q:arts=[a for a in arts if q in (a['title']+' '+a['tags']+' '+a['author']+' '+' '.join(e['name'] for e in a['links'])).casefold()]
        with db() as c:es=c.execute('SELECT id,name,kind FROM entities ORDER BY kind,name').fetchall()
        return render_template('gallery.html',art=arts,entities=es,filter_entity=entity_id,q=q,archived=archive)
    @app.get('/api/entities')
    def entity_options():
        with db() as c: rows=c.execute('SELECT id,name,kind FROM entities ORDER BY kind,name').fetchall()
        return jsonify([dict(r,label=KINDS[r['kind']]+' / '+r['name']) for r in rows])
    @app.get('/api/art')
    def art_api():return jsonify(assets(request.args.get('entity') or None))
    def links(c,asset_id,ids):
        if not isinstance(ids,list) or len(ids)>500:raise ValueError('Некорректные связи.')
        for i in ids:
            if not isinstance(i,str) or not c.execute('SELECT 1 FROM entities WHERE id=?',(i,)).fetchone():raise ValueError('Связанный объект не найден.')
        c.execute('DELETE FROM asset_links WHERE asset_id=?',(asset_id,))
        c.executemany('INSERT INTO asset_links VALUES (?,?,?)',[(asset_id,i,n) for n,i in enumerate(dict.fromkeys(ids))])
    @app.post('/art/upload')
    def upload():
        f=request.files.get('image')
        if not f or not f.filename:raise ValueError('Выберите изображение PNG, JPEG или WebP.')
        raw=f.read(16*1024*1024+1)
        if len(raw)>16*1024*1024:raise ValueError('Максимум 16 МБ на изображение.')
        Image.MAX_IMAGE_PIXELS=40_000_000
        try:
            with warnings.catch_warnings():
                warnings.simplefilter('error',Image.DecompressionBombWarning)
                im=Image.open(io.BytesIO(raw))
                if im.format not in ('PNG','JPEG','WEBP'):raise ValueError('Поддерживаются только PNG, JPEG и WebP. SVG запрещён.')
                if im.width*im.height>40_000_000:raise ValueError('Максимум 40 мегапикселей.')
                im.load();im=ImageOps.exif_transpose(im).convert('RGB')
        except (UnidentifiedImageError,OSError,Image.DecompressionBombWarning,Image.DecompressionBombError):raise ValueError('Файл повреждён или не является допустимым изображением.')
        title=request.form.get('title','').strip();alt=request.form.get('alt','').strip()
        if not title or not alt or len(title)>250 or len(alt)>1000:raise ValueError('Укажите название (до 250) и описание (до 1000 символов).')
        sha=hashlib.sha256(raw).hexdigest();id='art-'+sha[:20]
        source=request.form.get('source_url','').strip()
        if source and urlparse(source).scheme not in ('https','http'):raise ValueError('Источник должен быть HTTP(S)-ссылкой.')
        with FileLock(str(root/'data/write.lock')),db() as c:
            chosen=request.form.getlist('links')
            existing=c.execute('SELECT * FROM assets WHERE sha=?',(sha,)).fetchone()
            if existing:
                old=[r[0] for r in c.execute('SELECT entity_id FROM asset_links WHERE asset_id=?',(existing['id'],))]
                links(c,existing['id'],list(dict.fromkeys(old+chosen)))
                c.execute('UPDATE assets SET archived=0 WHERE id=?',(existing['id'],))
                event(c,'Связи существующего арта обновлены',existing['title'],category='Арт',target_url='/art?entity='+request.form.get('return_entity',''))
                flash('Такой файл уже есть: новые связи добавлены без дублирования.')
            else:
                links_check=[r[0] for r in c.execute('SELECT id FROM entities')]
                if any(i not in links_check for i in chosen):raise ValueError('Объект не найден.')
                (root/'media'/f'{sha}.original').write_bytes(raw)
                w,h=im.size;im.thumbnail((2560,2560));im.save(root/'media'/f'{sha}.webp','WEBP',quality=88)
                im.thumbnail((640,480));im.save(root/'media'/f'{sha}.thumb.webp','WEBP',quality=80)
                c.execute('INSERT INTO assets(id,sha,filename,original_name,title,alt,author,license,source_url,tags,width,height,created) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)',(id,sha,f'{sha}.webp',Path(f.filename).name,title,alt,request.form.get('author','')[:300],request.form.get('license','')[:300],source,request.form.get('tags','')[:1000],w,h,now()))
                links(c,id,chosen);event(c,'Арт загружен',title,target_url='/art')
                flash('Изображение добавлено в библиотеку и связанные карточки.')
        return redirect(url_for('gallery',entity=request.form.get('return_entity','')))
    @app.post('/api/art/<id>')
    def art_update(id):
        p=request.get_json()
        with FileLock(str(root/'data/write.lock')),db() as c:
            a=c.execute('SELECT * FROM assets WHERE id=?',(id,)).fetchone()
            if not a:abort(404)
            if 'metadata' in p:
                m=p['metadata']
                title=str(m.get('title','')).strip();alt=str(m.get('alt','')).strip()
                if not 1<=len(title)<=250 or not 1<=len(alt)<=1000:raise ValueError('Укажите название до 250 и описание до 1000 символов.')
                source=str(m.get('source_url','')).strip()
                if source and urlparse(source).scheme not in ('http','https'):raise ValueError('Источник должен быть HTTP(S)-ссылкой.')
                c.execute('UPDATE assets SET title=?,alt=?,author=?,license=?,source_url=?,tags=? WHERE id=?',(title,alt,str(m.get('author',''))[:300],str(m.get('license',''))[:300],source,str(m.get('tags',''))[:1000],id))
            if 'links' in p:links(c,id,p['links'])
            if 'archived' in p:c.execute('UPDATE assets SET archived=? WHERE id=?',(int(bool(p['archived'])),id))
            event(c,'Арт обновлён',a['title']+' · '+', '.join(k for k in ('metadata','links','archived') if k in p),category='Арт',target_url='/art')
        return jsonify(ok=True)
    @app.get('/media/<filename>')
    def media(filename):
        if not re.fullmatch(r'[a-f0-9]{64}(\.thumb)?\.webp',filename):abort(404)
        return send_from_directory(root/'media',filename,max_age=86400)
    # MWG: статический мост этапа 1 (docs/PLAN_spatial_lab.md) — нативный send_from_directory,
    # без фреймворков/CDN; CSP — заголовок из 3D_blocking/server.py.
    LAB=code.parent/'3D_blocking'
    @app.get('/lab/')
    @app.get('/lab/<path:path>')
    def spatial_lab(path='index.html'):
        target=(LAB/path).resolve()
        if not target.is_relative_to(LAB.resolve()) or not target.is_file():abort(404)
        resp=send_from_directory(LAB,path,max_age=0)
        resp.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'"
        return resp
    @app.get('/art/<id>/original')
    def art_original(id):
        with db() as c:a=c.execute('SELECT * FROM assets WHERE id=?',(id,)).fetchone()
        if not a:abort(404)
        return send_file(root/'media'/f"{a['sha']}.original",as_attachment=True,download_name=a['original_name'],mimetype='application/octet-stream')
    @app.get('/locations')
    def locations():
        with db() as c:es=c.execute("SELECT * FROM entities WHERE kind='location' ORDER BY rowid").fetchall()
        selected=request.args.get('id') or (es[0]['id'] if es else None)
        e=get_entity(selected) if selected else None
        if e and e['kind']!='location':abort(404)
        with db() as c:
            b=c.execute('SELECT * FROM boards WHERE entity_id=?',(selected,)).fetchone()
            history=c.execute('SELECT id,created FROM board_history WHERE entity_id=? ORDER BY id DESC LIMIT 50',(selected,)).fetchall()
        return render_template('locations.html',entities=es,entity=e,history=history,board=dict(b) if b else {'payload':'{"nodes":[],"edges":[]}','revision':0})
    # 2D-планировщик (PLAN_2D_PLANNER §3-§7, фаза P0): модель в payload-JSON boards;
    # лимиты 200/500 сохранены до замера производительности (см. AUDIT_REPORT_v1 §8).
    BOARD_NODE_TYPES={'entry','goal','extraction','threat','loot','anomaly','anchor','cover','npc','note'}
    BOARD_TYPE_ALIASES={'danger':'threat','exit':'extraction'}
    BOARD_LAYERS=['Surface','Underground','Iznanka','Spawn','Nav','Meta']
    BOARD_REQUIRES={'none','key','zenit','filter'}
    BOARD_EDGE_KINDS={'primary','secondary','conditional'}
    BOARD_DATA_LAYERS={'Surface':'DL_Surface','Underground':'DL_Underground','Iznanka':'DL_Iznanka','Spawn':'DL_Spawn','Nav':'DL_NavHints','Meta':None}
    def _board_number(value,field):
        if isinstance(value,bool) or not isinstance(value,(int,float)):raise ValueError(f'Поле «{field}» должно быть числом.')
        return value
    def normalize_board(b):
        if not isinstance(b,dict):raise ValueError('Схема должна быть объектом.')
        nodes=b.get('nodes');edges=b.get('edges')
        if not isinstance(nodes,list) or not isinstance(edges,list) or len(nodes)>200 or len(edges)>500:raise ValueError('Лимит: 200 узлов и 500 связей.')
        scale=_board_number(b.get('scale_cm_per_px',10),'scale_cm_per_px')
        if not 1<=scale<=100:raise ValueError('Масштаб: 1–100 см/пиксель.')
        scale=int(scale) if float(scale).is_integer() else scale
        normalized_nodes=[];ids=[]
        for n in nodes:
            if not isinstance(n,dict) or not isinstance(n.get('id'),str) or not n['id'] or len(n['id'])>100 or n['id'] in ids:raise ValueError('Некорректный ID узла.')
            ids.append(n['id'])
            if not isinstance(n.get('label'),str) or not 1<=len(n['label'])<=120:raise ValueError('Название узла: 1–120 символов.')
            node_type=BOARD_TYPE_ALIASES.get(n.get('type'),n.get('type'))
            if node_type not in BOARD_NODE_TYPES:raise ValueError('Неизвестный тип узла.')
            for axis,maxval in [('x',1040),('y',700)]:
                val=_board_number(n.get(axis),axis)
                if not 0<=val<=maxval:raise ValueError('Координаты за границей схемы.')
            layer=n.get('layer','Surface')
            if layer not in BOARD_LAYERS:raise ValueError('Неизвестный слой узла.')
            z=_board_number(n.get('z',0),'z')
            if not -10<=z<=100:raise ValueError('Этаж (z): от −10 до 100.')
            area=n.get('area_m2')
            if area is not None:
                area=_board_number(area,'area_m2')
                if not 0<=area<=1000000:raise ValueError('Площадь зоны: от 0 до 1000000 м².')
            requires=n.get('requires','none')
            if requires not in BOARD_REQUIRES:raise ValueError('Неизвестное требование узла.')
            normalized_nodes.append({'id':n['id'],'label':n['label'],'type':node_type,'x':n['x'],'y':n['y'],'layer':layer,'z':z,'area_m2':area,'requires':requires})
        normalized_edges=[];seen_pairs=set()
        for edge in edges:
            if not isinstance(edge,dict) or edge.get('from') not in ids or edge.get('to') not in ids or edge['from']==edge['to']:raise ValueError('Связь с несуществующим узлом.')
            pair=frozenset((edge['from'],edge['to']))
            if pair in seen_pairs:raise ValueError('Дублирующаяся связь между узлами.')
            seen_pairs.add(pair)
            kind=edge.get('kind','primary')
            if kind not in BOARD_EDGE_KINDS:raise ValueError('Неизвестный тип связи.')
            requires=edge.get('requires','none')
            if requires not in BOARD_REQUIRES:raise ValueError('Неизвестное требование связи.')
            if kind=='conditional' and requires=='none':raise ValueError('Для условной связи укажите требование: ключ, ЗЕНИТ или фильтр.')
            normalized_edges.append({'from':edge['from'],'to':edge['to'],'kind':kind,'requires':requires if kind=='conditional' else 'none'})
        return {'schema':2,'nodes':normalized_nodes,'edges':normalized_edges,'scale_cm_per_px':scale}
    @app.get('/api/boards/<id>')
    def board_get(id):
        e=get_entity(id)
        if e['kind']!='location':abort(404)
        with db() as c:b=c.execute('SELECT * FROM boards WHERE entity_id=?',(id,)).fetchone()
        if not b:return jsonify(revision=0,board={'nodes':[],'edges':[],'scale_cm_per_px':10})
        return jsonify(revision=b['revision'],board=json.loads(b['payload']))
    @app.get('/api/boards/<id>/history/<int:revision>')
    def board_revision(id,revision):
        with db() as c: r=c.execute('SELECT payload FROM board_history WHERE entity_id=? AND id=?',(id,revision)).fetchone()
        if not r:abort(404)
        return jsonify(board=json.loads(r['payload']))
    @app.post('/api/boards/<id>')
    def board_save(id):
        e=get_entity(id)
        if e['kind']!='location':raise ValueError('Схема доступна для локаций.')
        p=request.get_json();board=normalize_board(p.get('board',{}))
        payload=json.dumps(board,ensure_ascii=False)
        with FileLock(str(root/'data/write.lock')),db() as c:
            old=c.execute('SELECT * FROM boards WHERE entity_id=?',(id,)).fetchone();rev=old['revision'] if old else 0
            if p.get('revision')!=rev:raise Conflict('Схема изменилась в другом окне. Экспортируйте свой JSON перед обновлением.')
            if old:c.execute('INSERT INTO board_history(entity_id,payload,created) VALUES (?,?,?)',(id,old['payload'],now()))
            c.execute('INSERT INTO boards VALUES (?,?,?,?) ON CONFLICT(entity_id) DO UPDATE SET payload=excluded.payload,revision=excluded.revision,updated=excluded.updated',(id,payload,rev+1,now()))
            event(c,'Схема сохранена',e['name'],target_url='/locations?id='+id)
        return jsonify(revision=rev+1)
    @app.post('/api/boards/<id>/export')
    def board_export(id):
        # Экспорт в UE5.9-форматы (PLAN_2D_PLANNER §7): файлы в exports/<entity>/ рабочего пространства.
        e=get_entity(id)
        if e['kind']!='location':raise ValueError('Схема доступна для локаций.')
        with db() as c:b=c.execute('SELECT * FROM boards WHERE entity_id=?',(id,)).fetchone()
        if not b:raise ValueError('Сначала сохраните схему, затем экспортируйте её.')
        board=normalize_board(json.loads(b['payload']));scale=float(board['scale_cm_per_px'])
        meters=lambda v:round(v*scale/100,3);centimeters=lambda v:round(v*scale)
        schema2={'schema':2,'entity':id,'revision':b['revision'],'scale_cm_per_px':board['scale_cm_per_px'],'layers':BOARD_LAYERS,'data_layers':BOARD_DATA_LAYERS,
                 'nodes':[dict(n,x_m=meters(n['x']),y_m=meters(n['y']),x_cm=centimeters(n['x']),y_cm=centimeters(n['y'])) for n in board['nodes']],'edges':board['edges']}
        def csv_text(fieldnames,rows):
            stream=io.StringIO();writer=csv.DictWriter(stream,fieldnames=fieldnames);writer.writeheader()
            for row in rows:writer.writerow(row)
            return stream.getvalue()
        if board['nodes']:
            min_x=min(meters(n['x']) for n in board['nodes']);max_x=max(meters(n['x']) for n in board['nodes'])
            min_y=min(meters(n['y']) for n in board['nodes']);max_y=max(meters(n['y']) for n in board['nodes'])
            cell=64;cells=[{'cell_x':cx,'cell_y':cy} for cx in range(int(min_x//cell),int(max_x//cell)+1) for cy in range(int(min_y//cell),int(max_y//cell)+1)]
        else:min_x=max_x=min_y=max_y=0;cells=[]
        wp_grid={'cell_size_m':64,'bbox_m':{'min_x':min_x,'max_x':max_x,'min_y':min_y,'max_y':max_y},'cells':cells}
        datalayers={layer:{'data_layer':BOARD_DATA_LAYERS[layer],'nodes':sum(1 for n in board['nodes'] if n['layer']==layer)} for layer in BOARD_LAYERS}
        files={
            f'{id}.schema2.json':json.dumps(schema2,ensure_ascii=False,indent=2),
            'nodes.csv':csv_text(['id','label','type','layer','x_m','y_m','z','area_m2','requires'],[{'id':n['id'],'label':n['label'],'type':n['type'],'layer':n['layer'],'x_m':meters(n['x']),'y_m':meters(n['y']),'z':n['z'],'area_m2':'' if n['area_m2'] is None else n['area_m2'],'requires':n['requires']} for n in board['nodes']]),
            'edges.csv':csv_text(['from','to','kind','requires'],board['edges']),
            'pcg_points.csv':csv_text(['id','type','x_cm','y_cm','z'],[{'id':n['id'],'type':n['type'],'x_cm':centimeters(n['x']),'y_cm':centimeters(n['y']),'z':n['z']} for n in board['nodes'] if n['layer']=='Spawn']),
            'nav_hints.csv':csv_text(['from','to','kind'],[{'from':edge['from'],'to':edge['to'],'kind':edge['kind']} for edge in board['edges'] if edge['kind'] in ('primary','secondary')]),
            'wp_grid.json':json.dumps(wp_grid,ensure_ascii=False,indent=2),
            'datalayers.json':json.dumps(datalayers,ensure_ascii=False,indent=2),
        }
        outdir=root/'exports'/id;outdir.mkdir(parents=True,exist_ok=True)
        for filename,text in files.items():atomic(outdir/filename,text)
        return jsonify(revision=b['revision'],schema=2,directory=f'exports/{id}',files=sorted(files))
    @app.get('/search')
    def search():
        q=request.args.get('q','').strip()[:200];results=[]
        if q:
            with db() as c:
                for d in c.execute('SELECT * FROM documents'):
                    text=d['title']+' '+document_body(root,d);pos=text.casefold().find(q.casefold())
                    if pos>=0:results.append({'title':d['title'],'type':d['category'],'url':url_for('document',id=d['id']),'snippet':text[max(0,pos-70):pos+200]})
                for e in c.execute('SELECT * FROM entities'):
                    text=e['name']+' '+e['body'];pos=text.casefold().find(q.casefold())
                    if pos>=0:results.append({'title':e['name'],'type':KINDS[e['kind']],'url':url_for('entity',id=e['id']),'snippet':text[max(0,pos-70):pos+200]})
        return render_template('search.html',q=q,results=results)
    @app.get('/audit')
    def audit():
        report=json.loads((root/'docs/migration-report.json').read_text()) if (root/'docs/migration-report.json').exists() else {}
        with db() as c:
            entries=journal.filtered(c,{})
            versions=c.execute('SELECT * FROM gdd_versions ORDER BY id DESC').fetchall()
        return render_template('audit.html',report=report,entries=entries,versions=versions)
    @app.get('/changelog')
    def changelog():
        with db() as c:
            filters=request.args.to_dict()
            filters.setdefault('kind','curated')
            entries=journal.filtered(c,filters)
            versions=[r[0] for r in c.execute('SELECT DISTINCT version FROM change_entries ORDER BY version')]
        return render_template('changelog.html',entries=entries,versions=versions,filters=filters)
    @app.get('/changelog/entries/<int:id>')
    def change_entry(id):
        with db() as c:
            entry=c.execute('SELECT * FROM change_entries WHERE id=?',(id,)).fetchone()
            corrections=c.execute('SELECT id,summary FROM change_entries WHERE supersedes=? ORDER BY id',(id,)).fetchall()
        if not entry:abort(404)
        return render_template('change_entry.html',entry=entry,corrections=corrections)
    @app.route('/changelog/new',methods=['GET','POST'])
    def change_new():
        if request.method=='POST':
            p=request.form
            journal.valid_date(p.get('occurred_on',''))
            if p.get('initiator') not in ('Автор','Агент'):raise ValueError('Укажите инициатора.')
            supersedes=int(p['supersedes']) if p.get('supersedes','').isdigit() else None
            if p.get('supersedes') and supersedes is None:raise ValueError('Номер уточняемой записи должен быть целым.')
            with FileLock(str(root/'data/write.lock')),db() as c:
                entry_id=event(c,p.get('summary',''),p.get('detail',''),category=p.get('category',''),
                    scope=p.get('scope',''),reason=p.get('reason',''),initiator=p['initiator']+' (указан отправителем, без проверки личности)',
                    discussion_ref=p.get('discussion_ref',''),discussion_url=p.get('discussion_url',''),
                    target_url=p.get('target_url',''),occurred_on=p.get('occurred_on',''),supersedes=supersedes,
                    needs_context=False,record_kind='curated')
            return redirect(url_for('change_entry',id=entry_id))
        return render_template('change_new.html',today=now()[:10],supersedes=request.args.get('supersedes',''))
    @app.get('/export/changelog')
    def export_changelog():
        with db() as c:text=journal.markdown_export(c)
        return send_file(io.BytesIO(text.encode()),as_attachment=True,download_name='CHANGELOG.md',mimetype='text/markdown')
    @app.get('/export/markdown')
    def export_md():
        with FileLock(str(root/'data/write.lock')),db() as c:
            version=c.execute("SELECT value FROM meta WHERE key='gdd_version'").fetchone()[0]
            text=f'# MATERZERO — GDD v{version}\n\nЭкспорт рабочих документов и карточек. Источники могут противоречить друг другу; см. аудит.\n\n'
            for d in c.execute('SELECT * FROM documents ORDER BY rowid'):text+=f"\n\n---\n\n<!-- {d['id']} | {d['source']} -->\n\n"+document_body(root,d)
            text+='\n\n# Реестр объектов\n'
            for e in c.execute('SELECT * FROM entities ORDER BY kind,rowid'):text+=f"\n\n## {e['name']}\n\nID: `{e['id']}` · {KINDS[e['kind']]}\n\n{e['body']}\n"
            for a in assets():text+=f"\n\n### Арт: {a['title']}\n\nФайл: media/{a['filename']}\n\nОписание: {a['alt']}\n\nАвтор: {a['author']} · Права: {a['license']} · Источник: {a['source_url']}\n\nСвязи: "+', '.join(e['id'] for e in a['links'])
            text+='\n\n---\n\n'+journal.markdown_export(c)
            for b in c.execute('SELECT * FROM boards'):text+=f"\n\n## Схема {b['entity_id']}\n\n```json\n{b['payload']}\n```\n"
        return send_file(io.BytesIO(text.encode()),as_attachment=True,download_name=f'MaterZero_GDD_v{version}.md',mimetype='text/markdown')
    @app.get('/export/backup')
    def export_backup():
        with db() as c:version=c.execute("SELECT value FROM meta WHERE key='gdd_version'").fetchone()[0]
        return send_file(backup(root),as_attachment=True,download_name=f'MaterZero_workspace_v{version}.zip',mimetype='application/zip')
    @app.get('/print')
    def print_all():
        with db() as c:ds=[dict(d,body=document_body(root,d)) for d in c.execute('SELECT * FROM documents ORDER BY rowid')]
        return render_template('print.html',documents=ds)
    return app
