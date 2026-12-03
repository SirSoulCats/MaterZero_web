"""Journal browser integration. Use ONLY a disposable workspace; creates records."""
import argparse
import json
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect


def run(base, output):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    tag='QA JOURNAL '+str(time.time_ns())
    errors=[];checks=[]
    with sync_playwright() as p:
        browser=p.chromium.launch()
        page=browser.new_page(viewport={'width':1440,'height':1000})
        page.on('pageerror',lambda e:errors.append(str(e)))
        for path in ['/changelog','/changelog/new','/audit']:
            assert page.goto(base+path).status==200
            assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
        page.goto(base+'/changelog/new')
        page.locator('[name=summary]').fill(tag+' · Проверка сводки')
        page.locator('[name=detail]').fill('Только отдельная копия. Не игровое правило.')
        page.locator('[name=reason]').fill('Проверка нативной формы, фильтров и связи с аудитом')
        page.locator('[name=scope]').fill('Тестовый журнал')
        page.locator('[name=category]').select_option('Исправлено')
        page.locator('[name=occurred_on]').fill('2026-12-01')
        page.locator('[name=initiator][value="Автор"]').check()
        page.locator('[name=discussion_ref]').fill('QA: авторизован только изолированный тест')
        page.locator('button[type=submit]').click()
        expect(page.locator('main')).to_contain_text(tag+' · Проверка сводки')
        original_url=page.url
        checks.append('Нативная POST-форма создаёт сводку с датой, причиной и основанием')
        page.goto(base+'/changelog')
        expect(page.locator('#change-kind')).to_have_value('curated')
        assert page.locator('.change-record').filter(has_text='Автоматическая операция аудита').count()==0
        page.locator('#change-query').fill(tag)
        page.locator('#change-category').select_option('Исправлено')
        page.locator('#date-from').fill('2026-12-01');page.locator('#date-to').fill('2026-12-01')
        page.get_by_role('button',name='Применить фильтры').click()
        expect(page.locator('.change-record')).to_have_count(1)
        checks.append('По умолчанию отобранные сводки; категория + диапазон дат + поиск дают одну запись')
        page.goto(original_url)
        page.get_by_role('link',name='Добавить уточнение').click()
        page.locator('[name=summary]').fill(tag+' · Уточнение')
        page.locator('[name=detail]').fill('Новая запись вместо изменения первой.')
        page.locator('[name=reason]').fill('Проверка append-only интерфейса')
        page.locator('[name=scope]').fill('Тестовый журнал')
        page.locator('[name=initiator][value="Агент"]').check()
        page.locator('button[type=submit]').click()
        page.goto(original_url);expect(page.locator('main')).to_contain_text(tag+' · Уточнение')
        checks.append('Уточнение создаётся отдельно и связано с исходной неизменённой записью')
        page.goto(base+'/documents/gp-03?edit=1')
        body=page.locator('#body').input_value()
        page.locator('#body').fill(body+'\nQA JOURNAL · Тест контекста.\n')
        page.locator('main .journal-context summary').click()
        page.locator('main [name=journal_reason]').fill(tag+' · Обоснование через редактор')
        page.locator('main [name=journal_category]').select_option('Исправлено')
        page.locator('main [name=journal_discussion_ref]').fill('QA disposable')
        page.get_by_role('button',name='Сохранить документ',exact=True).click()
        page.goto(base+'/changelog?kind=operation&q='+__import__('urllib.parse',fromlist=['quote']).quote(tag)+'')
        expect(page.locator('.change-record')).to_have_count(1)
        expect(page.locator('.change-record')).to_contain_text('Обоснование через редактор')
        checks.append('Сохранение документа → автоматическая операция с введённым контекстом; не сводка')
        # Verify the JSON path uses the same structured fields.
        page.goto(base+'/locations')
        page.locator('#board-app .journal-context summary').click()
        page.locator('#board-api-reason').fill(tag+' · Контекст API схемы')
        page.locator('#board-save').click()
        expect(page.locator('#board-status')).to_contain_text('Сохранена редакция')
        page.goto(base+'/changelog?kind=operation&q=Контекст%20API%20схемы')
        expect(page.locator('.change-record')).to_have_count(1)
        checks.append('JSON API сохранения схемы передаёт основание в общий реестр')
        for width in [390,768,1440]:
            page.set_viewport_size({'width':width,'height':900})
            for path in ['/changelog','/changelog/new','/audit',original_url.removeprefix(base)]:
                page.goto(base+path)
                assert not page.evaluate('document.documentElement.scrollWidth>innerWidth'),(width,path)
            page.goto(base+'/changelog')
            page.screenshot(path=str(output/f'changelog-{width}.png'),full_page=True)
        checks.append('Changelog, форма, аудит, запись: 390/768/1440px без overflow')
        page.set_viewport_size({'width':1440,'height':1000});page.goto(base+'/changelog')
        page.keyboard.press('Tab');expect(page.locator('.skip')).to_be_focused()
        page.keyboard.press('Enter');expect(page.locator('#main')).to_be_focused()
        page.locator('#change-query').focus();page.keyboard.type('QA JOURNAL');page.keyboard.press('Enter')
        expect(page.locator('.change-record').first).to_be_visible()
        checks.append('Клавиатура: skip-link → main, ввод и Enter фильтра')
        nojs=browser.new_context(java_script_enabled=False)
        basic=nojs.new_page();assert basic.goto(base+'/changelog?q='+__import__('urllib.parse',fromlist=['quote']).quote(tag)+'').status==200
        expect(basic.locator('.change-record').first).to_be_visible()
        nojs.close();checks.append('Чтение и GET-фильтрация Changelog без JavaScript')
        browser.close()
    assert not errors,errors
    report={'browser':'Playwright Chromium','disposable_base':base,'checks':checks,'javascript_errors':errors}
    (output/'journal-browser-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base-url',required=True);p.add_argument('--output',required=True)
    args=p.parse_args();run(args.base_url,args.output)
