"""Optional one-time import of clearly marked photo references. Internet needed only here."""
import io
import sys
import urllib.request
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from studio.app import create_app
from studio.storage import uid

PHOTOS=[
 {'file':'photo-1759722127915-8a24a9c547a8','title':'ДЕМО · Бетон и масштаб','alt':'Пробный архитектурный референс: бетонные блоки здания и наружные лестницы. Это фотография реального здания, не арт MaterZero и не канон.','author':'Declan Sun','source_url':'https://unsplash.com/photos/concrete-brutalist-building-with-outdoor-stairs-and-trees-tiSRaLLbroE','tags':'демо, не канон, референс, архитектура','objects':[('location','Рубеж'),('location','Прометей')]},
 {'file':'photo-1762965619718-26dd70adbd51','title':'ДЕМО · Свет в коридоре','alt':'Пробный референс освещения: тёмный индустриальный проход с отражением света на полу. Для карточки Глухаря показана среда, а не внешний вид существа. Не канон MaterZero.','author':'Eugene Chystiakov','source_url':'https://unsplash.com/photos/dark-industrial-hallway-with-reflective-floor-k4oGhHRo0ck','tags':'демо, не канон, референс, свет, среда','objects':[('location','Прометей'),('enemy','Глухарь')]},
 {'file':'photo-1761963494742-133d9f922879','title':'ДЕМО · Туман и силуэты','alt':'Пробный референс атмосферы: хвойный лес на склоне в плотном тумане. Для Глухаря это референс среды, не концепт существа. Не канон MaterZero.','author':'Chris Linnett','source_url':'https://unsplash.com/photos/dark-evergreen-forest-shrouded-in-thick-fog-BoezF2tPJbI','tags':'демо, не канон, референс, атмосфера, лес','objects':[('location','Мёртвый лес'),('enemy','Глухарь')]}
]

def seed(root=None):
    app=create_app(root);client=app.test_client();client.get('/')
    with client.session_transaction() as s:token=s['csrf']
    for photo in PHOTOS:
        url='https://images.unsplash.com/'+photo['file']+'?fm=jpg&q=85&w=1800&fit=max'
        req=urllib.request.Request(url,headers={'User-Agent':'MaterZeroStudio/0.1 demo reference import'})
        with urllib.request.urlopen(req,timeout=40) as r:raw=r.read()
        fields={k:photo[k] for k in ['title','alt','author','source_url','tags']}
        fields.update(csrf=token,license='Unsplash License · фото-референс, не игровой ассет',links=[uid(k,n) for k,n in photo['objects']],image=(io.BytesIO(raw),photo['file']+'.jpg'))
        response=client.post('/art/upload',data=fields,content_type='multipart/form-data')
        if response.status_code!=302:raise RuntimeError(response.data.decode()[:1000])
        print(photo['title'],'imported',len(raw),'bytes')
if __name__=='__main__':seed()
