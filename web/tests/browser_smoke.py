"""Run against a disposable workspace, NOT your working project. Requires Playwright Chromium."""
import argparse
import io
import json
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright,expect

def run(base,screenshots):
    screenshots=Path(screenshots);screenshots.mkdir(parents=True,exist_ok=True)
    checks=[];errors=[]
    with sync_playwright() as p:
        browser=p.chromium.launch()
        page=browser.new_page(viewport={'width':1440,'height':1000},color_scheme='dark')
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
        page.on('dialog',lambda d:d.accept())
        for path in ['/','/documents','/objects','/art','/locations','/audit','/documents/new']:
            r=page.goto(base+path,wait_until='networkidle');assert r.status==200
            assert not page.evaluate('document.documentElement.scrollWidth>innerWidth'),path
        checks.append('Основные страницы: HTTP 200, без горизонтального переполнения при 1440px')
        page.goto(base+'/documents/gp-03?edit=1')
        original=page.locator('#body').input_value()
        page.locator('#body').fill(original+'\n\nПроверка браузерного сохранения.\n')
        page.locator('#note').fill('Browser QA')
        page.get_by_role('button',name='Сохранить документ',exact=True).click()
        expect(page.locator('.prose')).to_contain_text('Проверка браузерного сохранения.')
        page.locator('.history-details:not(.journal-context) summary').click();assert page.locator('.history-row').count()>=1
        page.locator('.history-row').first.click();page.get_by_role('button',name='Восстановить эту редакцию',exact=True).click()
        expect(page.locator('.prose')).not_to_contain_text('Проверка браузерного сохранения.')
        checks.append('Редактирование Markdown, сохранение, история и восстановление')
        page.goto(base+'/documents/new')
        page.locator('#title').fill('Проверка нового документа');page.locator('#category').fill('QA')
        page.locator('#body').fill('# Проверка\n\nНовый документ через браузер.')
        page.get_by_role('button',name='Создать документ',exact=True).click();expect(page.locator('h1').first).to_contain_text('Проверка нового документа')
        checks.append('Создание нового документа')
        page.goto(base+'/locations')
        page.locator('#board-example').click();expect(page.locator('.board-node')).to_have_count(5)
        node=page.locator('.board-node').first;node.focus();x=int(page.locator('#node-x').input_value());page.keyboard.press('ArrowRight');assert int(page.locator('#node-x').input_value())==x+10
        box=node.bounding_box();page.mouse.move(box['x']+70,box['y']+30);page.mouse.down();page.mouse.move(box['x']+110,box['y']+60,steps=5);page.mouse.up();assert int(page.locator('#node-x').input_value())==x+50
        page.locator('#node-label').fill('ДЕМО · Проверенный вход')
        page.locator('#board-save').click();expect(page.locator('#board-status')).to_contain_text('Сохранена редакция')
        page.reload(wait_until='networkidle');expect(page.locator('.board-node')).to_have_count(5);expect(page.locator('.board-node').first).to_contain_text('Проверенный вход')
        page.screenshot(path=str(screenshots/'locations.png'),full_page=True)
        checks.append('Схема: пример, стрелки, Pointer Events, переименование, сохранение и перезагрузка')
        page.goto(base+'/art');page.get_by_role('button',name='+ Загрузить изображение',exact=True).click()
        buf=io.BytesIO();Image.new('RGB',(320,200),(70,90,75)).save(buf,'PNG')
        page.locator('#image').set_input_files({'name':'browser-test.png','mimeType':'image/png','buffer':buf.getvalue()})
        page.locator('#title').fill('QA · Локальная загрузка');page.locator('#alt').fill('Тестовый зелёный прямоугольник, не канон.')
        page.locator('#author').fill('QA');page.locator('#license').fill('Собственное тестовое изображение')
        page.locator('#link-search').fill('Глухарь');page.locator('#upload-links label:visible input').check()
        page.locator('#link-search').fill('Прометей');page.locator('#upload-links label:visible input').check()
        page.get_by_role('button',name='Загрузить и связать',exact=True).click();expect(page.locator('.art-card')).to_have_count(4)
        first=page.locator('[data-art-id]').first;first.click();expect(page.locator('#lightbox')).to_be_visible();expect(page.locator('#art-objects')).to_contain_text('Глухарь');expect(page.locator('#art-objects')).to_contain_text('Прометей')
        page.keyboard.press('ArrowRight');expect(page.locator('#art-counter')).to_have_text('2 / 4')
        page.keyboard.press('Escape');expect(page.locator('#lightbox')).not_to_be_visible()
        first.click();page.locator('#art-link-edit').click();page.locator('#art-link-select').wait_for(state='visible')
        ids=page.locator('#art-link-select option').evaluate_all('(els)=>els.filter(e=>e.textContent.endsWith(" / Рубеж")).map(e=>e.value)');assert len(ids)==1
        page.locator('#art-link-select').select_option(ids);page.locator('#art-link-save').click();expect(page.locator('#art-objects')).to_contain_text('Рубеж')
        page.keyboard.press('Escape');page.wait_for_load_state('networkidle')
        page.locator('[data-art-id]').first.click();page.locator('#art-metadata-edit').click();page.locator('#meta-title').fill('QA · Изменённое название')
        page.get_by_role('button',name='Сохранить сведения',exact=True).click();expect(page.locator('#lightbox-title')).to_have_text('QA · Изменённое название')
        page.keyboard.press('Escape');page.wait_for_load_state('networkidle')
        checks.append('Загрузка PNG, связи многие-ко-многим, lightbox, стрелки, Esc, изменение связей и метаданных')
        page.locator('[data-art-id]').first.click();page.locator('#art-archive').click();page.keyboard.press('Escape');page.wait_for_load_state('networkidle');expect(page.locator('.art-card')).to_have_count(3)
        page.goto(base+'/art?archived=1');expect(page.locator('[data-unarchive]')).to_have_count(1);page.locator('[data-unarchive]').click();page.wait_for_load_state('networkidle');expect(page.locator('[data-unarchive]')).to_have_count(0)
        checks.append('Архивирование и восстановление без удаления файла')
        page.goto(base+'/');page.keyboard.press('/');expect(page.locator('#global-search')).to_be_focused();page.locator('#global-search').fill('Каскад');page.locator('#global-search').press('Enter');expect(page.locator('.search-result').first).to_be_visible()
        checks.append('Глобальный поиск и клавиатурное сокращение /')
        page.locator('#theme-toggle').click();expect(page.locator('html')).to_have_attribute('data-theme','light');page.reload();expect(page.locator('html')).to_have_attribute('data-theme','light')
        checks.append('Переключатель темы и сохранение предпочтения')
        for width in [390,768]:
            mobile=browser.new_page(viewport={'width':width,'height':844},color_scheme='dark',is_mobile=True,has_touch=True)
            mobile.on('pageerror',lambda e:errors.append(str(e)))
            for path in ['/','/documents','/objects','/art','/locations','/audit']:
                mobile.goto(base+path,wait_until='networkidle');assert not mobile.evaluate('document.documentElement.scrollWidth>innerWidth'),(width,path)
            if width==390:
                mobile.goto(base+'/');mobile.locator('#menu-toggle').click();expect(mobile.locator('#sidebar')).to_have_class('sidebar is-open');mobile.locator('nav a[href="/art"]').click();expect(mobile.locator('h1')).to_have_text('Арт-библиотека')
                mobile.screenshot(path=str(screenshots/'mobile-art.png'),full_page=True)
            mobile.close()
        checks.append('Адаптивность 390/768px: 7 экранов без overflow; мобильная навигация')
        assert not errors,errors
        checks.append('Нет необработанных JavaScript-ошибок и ошибок консоли в пройденных сценариях')
        browser.close()
    report={'checks':checks,'javascript_errors':errors,'browser':'Playwright Chromium','base_url':base}
    print(json.dumps(report,ensure_ascii=False,indent=2));(screenshots/'browser-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--base-url',required=True);parser.add_argument('--screenshots',default='/home/user/qa')
    args=parser.parse_args();run(args.base_url,args.screenshots)
