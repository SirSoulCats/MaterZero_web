"""One-time, idempotent migration. Never overwrites an existing workspace."""
import json
import re
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from bs4 import BeautifulSoup
from markdownify import markdownify
from studio.storage import init, connect, uid, digest, now, atomic, event

CATEGORIES={'ov':'Обзор','gp':'Геймплей','iz':'Изнанка','hub':'Хаб и Город','nar':'Нарратив','en':'Бестиарий','bal':'Баланс','cat':'Каталоги','loc':'Локации','art':'Арт','tech':'Технологии и VS','aud':'Аудит исходника'}
JSON_NAMES={'meta':'Метаданные','canon_rules':'Правила канона','overview':'Паспорт проекта','gameplay':'Геймплей','izanka':'Изнанка','data_sz_zenit':'DATA, SZ и ЗЕНИТ','rubezh':'Рубеж','prohodchik':'Проходчик','city':'Город','coop':'Кооп','narrative':'Нарратив','contracts':'Контракты','balance':'Баланс','enemies':'Враги','catalogs':'Каталоги','vertical_slice':'Vertical Slice','roadmap':'Дорожная карта','completeness':'Заявленная готовность'}

def md(html):
    html=BeautifulSoup(str(html),'html.parser')
    for tags in html.select('.tags'):
        tags.string=' · '.join(x.get_text(' ',strip=True) for x in tags.select('span'))
    return markdownify(str(html),heading_style='ATX',bullets='-').strip()
def clean(t): return re.sub(r'^[\s\d.]+','',re.sub('[▼✅🟡🔴🟠🟢🗺️🎨]','',t)).strip()
def structure(o,level=2):
    out=[]
    if isinstance(o,dict):
        for k,v in o.items():
            if isinstance(v,(dict,list)):
                out+=['#'*min(level,6)+' '+str(k),'',structure(v,level+1),'']
            else: out+=['- **'+str(k)+'**: '+str(v)]
    elif isinstance(o,list):
        if o and all(isinstance(v,dict) and all(not isinstance(x,(dict,list)) for x in v.values()) for v in o):
            keys=list(dict.fromkeys(k for row in o for k in row))
            esc=lambda x:str(x if x is not None else '—').replace('|','\\|').replace('\n','<br>')
            out+=['| '+' | '.join(keys)+' |','| '+' | '.join(['---']*len(keys))+' |']
            out+=['| '+' | '.join(esc(row.get(k,'')) for k in keys)+' |' for row in o]
        else:
            for i,v in enumerate(o):
                out+=([f'### {i+1}',structure(v,level+1)] if isinstance(v,(dict,list)) else ['- '+str(v)])
    else: out=[str(o)]
    return '\n'.join(out)

def migrate(root):
    root=Path(root); init(root)
    with connect(root) as c:
        if c.execute('SELECT count(*) FROM documents').fetchone()[0]: return
        s=BeautifulSoup((root/'originals/old_gdd_v2.5.html').read_text(encoding='utf-8'),'html.parser')
        j=json.loads((root/'originals/addition_v2.5.json').read_text(encoding='utf-8'))
        def doc(id,title,category,body,source):
            path=f'content/{id}.md'; atomic(root/path,body+'\n')
            c.execute('INSERT INTO documents VALUES (?,?,?,?,?,?,?)',(id,title,category,path,source,'Импорт',now()))
        for page in s.select('.page'):
            secs=page.select('.sec')
            if not secs: secs=[page]
            for i,sec in enumerate(secs,1):
                title=clean(sec.select_one('h2').get_text(' ',strip=True)) if sec.select_one('h2') else CATEGORIES[page['id']]
                part=BeautifulSoup(str(sec),'html.parser')
                for q in part.select('.sh,.tbar,button'): q.decompose()
                body=md(part)
                doc(f"{page['id']}-{i:02}",title,CATEGORIES[page['id']],f'# {title}\n\n> Перенесено из HTML v2.5. Числа и формулировки не переутверждены.\n\n'+body,'old_gdd_v2.5.html')
        for k,v in j.items():
            title='JSON · '+JSON_NAMES.get(k,k)
            doc('json-'+k,title,'Дополнения JSON',f'# {title}\n\n> Отдельный срез addition_v2.5.json. Не заменяет автоматически HTML. Имена ключей сохранены для трассировки.\n\n'+structure(v),'addition_v2.5.json')
        def entity(kind,name,body,group='',source='addition_v2.5.json',status='Импорт'):
            id=uid(kind,name)
            previous=c.execute('SELECT body FROM entities WHERE id=?',(id,)).fetchone()
            if previous and previous['body']!=body:
                c.execute('UPDATE entities SET body=body || ? WHERE id=?',('\n\n## Дополнительная запись источника\n\n'+body,id))
            else:
                c.execute('INSERT OR IGNORE INTO entities VALUES (?,?,?,?,?,?,?,?)',(id,kind,name,group,body,source,status,now()))
            return id
        # Rich enemy cards from HTML, not merely abbreviated JSON.
        cards={}
        for ec in s.select('#en .ec'):
            h=ec.select_one('h4')
            if h:
                name=re.split(r'\s*\(старое:|\s*—',h.get_text(' ',strip=True))[0].strip()
                cards[name]=md(ec)
        groups={}
        for g,rows in j['enemies']['cards'].items():
            for r in rows:groups[r['name']]={'dozor':'Дозор','oskolki':'Осколки','volnye':'Вольные','infected':'Заражённые','environmental':'Средовые','automatons':'Автоматоны','bosses':'Боссы'}.get(g,g)
        excluded={'Дозор','Вольные'}
        for r in j['enemies']['renames']:
            if r['new'] in excluded:continue
            name=r['new']; card=cards.get(name)
            if name=='Архитектор': card='# Архитектор\n\n'+structure(j['narrative']['act3']['architect'])+'\n\n'+structure(j['narrative']['act3']['boss_fight'])+'\n\nИсточник: narrative.act3. Требует пересмотра по открытому вопросу об упрощении боя.'
            entity('enemy',name,card or f"# {name}\n\nСтарое имя: {r['old']}. Код: {r['code']}.\n\nПолная карточка в исходнике отсутствует. Нужны поведение, телеграфы, контрплей, лут и критерии тестирования.",groups.get(name,'Без карточки'),'HTML + JSON','Импорт' if card else 'Нужна карточка')
        for r in j['izanka']['izanka_enemies']+j['izanka']['type_b_threats']:
            entity('enemy',r.get('new',r.get('name')),structure(r),'Изнанка',status='Нужна карточка')
        for r in j['narrative']['characters']:entity('character',r['name'],structure(r),'Нарратив')
        for r in j['city']['traders']:entity('character',r['name'],structure(r),'Город')
        # Parse every row from full catalogs (40 weapons etc.).
        catsecs=s.select('#cat .sec')
        def table_entities(table,kind,group):
            rows=table.select('tr'); headers=[x.get_text(' ',strip=True) for x in rows[0].select('th,td')]
            for row in rows[1:]:
                vals=[x.get_text(' ',strip=True) for x in row.select('td')]
                if len(vals)<2:continue
                fields=dict(zip(headers,vals)); name=clean(vals[1])
                entity(kind,name,'# '+name+'\n\n'+'\n'.join(f'- **{k}**: {v}' for k,v in fields.items()),group,'old_gdd_v2.5.html')
        for t,g in zip(catsecs[0].select('table'),['VS / список 10','Post-MVP','Легендарное']):table_entities(t,'weapon',g)
        for idx,kind in [(1,'attachment'),(2,'medicine')]:
            for t in catsecs[idx].select('table'):table_entities(t,kind,'Каталог v2.5')
        ts=catsecs[3].select('table')
        table_entities(ts[0],'artifact','Каталог v2.5')
        # Components have code as first column and name as second.
        table_entities(ts[1],'component','Каталог v2.5')
        for branch,rows in j['data_sz_zenit']['zenit_perks'].items():
            if isinstance(rows,list):
                for r in rows:entity('perk',r['name'],structure(r),branch)
        for r in j['gameplay']['anomalies']:entity('anomaly',r['name'],structure(r),'Аномалии')
        locs=list(dict.fromkeys(j['vertical_slice']['locations']+j['narrative']['act1']['locations']+['Химзавод','Мёртвый лес','Заря-7','Сектор Нуль','Эдем','Красный Октябрь','Рубикон']))
        for name in locs:
            entity('location',name,f'# {name}\n\nНазвание присутствует в исходниках v2.5. Подробный паспорт локации не предоставлен.\n\n## Назначение\nТребует заполнения.\n\n## Маршруты, угрозы и награды\nТребует заполнения.\n\n## Критерии проверки\nПроверить доступность цели и эвакуации после Каскада.','VS' if name in j['vertical_slice']['locations'] else 'Мир',status='Черновик')
        # Empty boards: no invented map is presented as canon.
        for r in c.execute("SELECT id FROM entities WHERE kind='location'").fetchall():
            c.execute('INSERT INTO boards VALUES (?,?,?,?)',(r['id'],json.dumps({'nodes':[],'edges':[]},ensure_ascii=False),0,now()))
        manifest={p.name:{'sha256':__import__('hashlib').sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in (root/'originals').iterdir() if p.is_file()}
        atomic(root/'docs/source-manifest.json',json.dumps(manifest,ensure_ascii=False,indent=2))
        event(c,'Миграция v2.5','Оригиналы сохранены. Разделы HTML и все верхнеуровневые ключи JSON перенесены раздельно.')
        report={'documents':c.execute('SELECT count(*) FROM documents').fetchone()[0],'entities':dict(c.execute('SELECT kind,count(*) FROM entities GROUP BY kind').fetchall()),'html_sections':len(s.select('.sec')),'json_sections':len(j),'version':'2.5'}
        atomic(root/'docs/migration-report.json',json.dumps(report,ensure_ascii=False,indent=2))
        print(report)
if __name__=='__main__':migrate(Path(__file__).resolve().parents[1])
