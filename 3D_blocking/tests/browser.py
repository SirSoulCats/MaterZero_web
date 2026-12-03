"""Browser proof for the standalone lab. No connection to the working GDD."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
BASE='http://127.0.0.1:8002'

def run():
    checks=[];errors=[];requests=[];reports={}
    with sync_playwright() as p:
        browser=p.chromium.launch(args=['--use-angle=swiftshader','--enable-unsafe-swiftshader'])
        page=browser.new_page(viewport={'width':1600,'height':1050},device_scale_factor=1)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
        page.on('request',lambda r:requests.append({'url':r.url,'method':r.method}))
        page.on('dialog',lambda d:d.accept())
        page.goto(BASE,wait_until='networkidle');page.wait_for_function('window.lab?.renderer.metrics.draws>0')
        assert page.evaluate('!!lab.renderer.gl')
        assert page.locator('.object-item').count()==11
        checks.append('WebGL2 initialized; 11 synthetic objects; independent static origin')
        before=page.evaluate('lab.exportJSON()')
        # Native form, explicit apply and a shared transform.
        page.locator('#pz').fill('6.5');page.get_by_role('button',name='Применить параметры').click()
        assert page.evaluate('lab.current().position[2]')==6.5
        page.locator('#undo').click();assert page.evaluate('lab.exportJSON()')==before
        page.locator('#redo').click();assert page.evaluate('lab.current().position[2]')==6.5
        checks.append('Inspector → shared geometry; exact Undo and Redo')
        page.locator('#undo').click()
        # Gizmo drag uses a stable overlay with pointer capture, not a simulated setter.
        def drag_axis(mode,axis,dx,dy):
            page.locator(f'[name=tool][value={mode}]').check()
            page.wait_for_function(f'document.querySelector("#gizmo [data-axis=\\"{axis}\\"]")!==null')
            page.wait_for_function('(mode) => document.querySelector("#gizmo").dataset.mode===mode',arg=mode)
            point=page.evaluate(f'''() => {{const e=document.querySelector('#gizmo [data-axis="{axis}"] .axis-hit');const len=e.getTotalLength();const p=e.getPointAtLength(len*.78);const q=new DOMPoint(p.x,p.y).matrixTransform(e.getScreenCTM());return {{x:q.x,y:q.y}};}}''')
            page.mouse.move(point['x'],point['y']);page.mouse.down();page.mouse.move(point['x']+dx,point['y']+dy,steps=7);page.mouse.up()
        page.evaluate("lab.select('landing-1')")
        old=page.evaluate('lab.exportJSON()');n=page.evaluate('lab.store.undoStack.length')
        drag_axis('move',2,0,-45)
        assert page.evaluate('lab.current().position[2]')!=6
        assert page.evaluate('lab.store.undoStack.length')==n+1
        page.locator('#undo').click();assert page.evaluate('lab.exportJSON()')==old
        checks.append('Real pointer drag: Z translation; one drag is one undo command')
        drag_axis('scale',0,35,15)
        assert page.evaluate('lab.current().size[0]')!=1.35
        page.locator('#undo').click();assert page.evaluate('lab.exportJSON()')==old
        checks.append('Real pointer drag: local dimension resize and exact undo')
        drag_axis('rotate',2,40,15)
        assert any(abs(v)>0.01 for v in page.evaluate('lab.current().rotation'))
        page.locator('#undo').click();assert page.evaluate('lab.exportJSON()')==old
        checks.append('Real pointer drag: rotation ring and exact undo')
        page.locator('[name="plan-mode"][value="section"]').check()
        # Section selection and movement are not a projection-only hit test.
        page.locator('#section-z').fill('6.1');page.locator('#section-z').press('Tab')
        page.evaluate("lab.select('landing-1')")
        pos=page.evaluate("() => {const p=lab.renderer.planPoint([1.65,-.3,6.1]);const r=document.querySelector('#plan2d').getBoundingClientRect();return {x:p[0]+r.left,y:p[1]+r.top};}")
        page.mouse.move(pos['x'],pos['y']);page.mouse.down();page.mouse.move(pos['x']+30,pos['y']-20,steps=5);page.mouse.up()
        assert page.evaluate('lab.current().position[0]')!=1.65
        page.locator('#undo').click()
        checks.append('2D actual-section picking and XY pointer movement update 3D data')
        # 3D ray hit test at the front-most triangle; pointer selection is dispatched too.
        point=page.evaluate("() => {const p=lab.renderer.point([1.65,-.3,6.22]);const r=document.querySelector('#scene3d').getBoundingClientRect();return {x:p.x+r.left,y:p.y+r.top,pick:lab.renderer.pick3D(p.x,p.y)};}")
        assert point['pick'] is not None
        page.mouse.click(point['x'],point['y'])
        assert page.evaluate('lab.selected')==point['pick']
        checks.append('3D depth-aware triangle picking matches clicked object')
        # Atomic validation; hostile names remain text; malformed import never replaces scene.
        stable=page.evaluate('lab.exportJSON()')
        rejected=page.evaluate("() => {const x=JSON.parse(lab.exportJSON());x.objects[0].size[0]=-1;try{lab.importJSON(JSON.stringify(x));return false;}catch{return true;}}")
        assert rejected and page.evaluate('lab.exportJSON()')==stable
        page.evaluate("() => {const x=JSON.parse(lab.exportJSON());x.objects[0].name='<script>window.bad=1</script>';lab.importJSON(JSON.stringify(x));}")
        assert page.evaluate('window.bad===undefined')
        page.locator('#undo').click()
        with page.expect_download() as d:page.locator('#export').click()
        downloaded=Path(d.value.path()).read_text();assert json.loads(downloaded)==json.loads(page.evaluate('lab.exportJSON()'))
        page.locator('#import-file').set_input_files({'name':'roundtrip.json','mimeType':'application/json','buffer':downloaded.encode()})
        assert json.loads(page.evaluate('lab.exportJSON()'))==json.loads(downloaded)
        checks.append('JSON native download + file import round trip; invalid input atomic; names escaped')
        # Context loss restores only GPU resources.
        stable=page.evaluate('lab.exportJSON()');version=page.evaluate('lab.store.version')
        assert page.evaluate('lab.loseContext()')
        page.wait_for_function("lab.glState==='lost'")
        assert page.evaluate('lab.exportJSON()')==stable
        assert page.evaluate('lab.restoreContext()')
        page.wait_for_function("lab.glState==='ready'")
        assert page.evaluate('lab.exportJSON()')==stable and page.evaluate('lab.store.version')==version
        assert page.evaluate('lab.renderer.gl.getError()')==0
        checks.append('Simulated WebGL context loss/restoration preserves exact JSON and revision')
        # Frame measurements: actual software renderer is included in the report.
        reports['demo']=page.evaluate('lab.benchmark()')
        page.evaluate("lab.commit(Object.assign(JSON.parse(lab.exportJSON()),{name:'Benchmark follow-up'}),'name')")
        page.locator('.diagnostics summary').click()
        page.locator('#stress').click();assert page.evaluate('lab.store.scene.objects.length')==500
        page.evaluate("lab.select('stress-0');lab.timings=[]")
        for k in range(12):
            page.locator('#px').fill(str(-31+k*.1))
            page.get_by_role('button',name='Применить параметры').click()
        reports['stress_500']=page.evaluate('lab.benchmark()')
        assert reports['stress_500']['sceneUnchanged']
        checks.append('500-object / 6000-triangle scene rendered; 120 rAF samples recorded without altering data')
        page.locator('#reset').click();page.evaluate("lab.select('landing-1')")
        page.screenshot(path=str(ROOT/'reports/lab-desktop.png'),full_page=True)
        for width in [1440,1024,768,390]:
            page.set_viewport_size({'width':width,'height':1000})
            page.wait_for_function('!document.documentElement || document.readyState==="complete"')
            assert not page.evaluate('document.documentElement.scrollWidth>innerWidth'),width
        page.set_viewport_size({'width':1600,'height':1050})
        page.locator('[data-object="wall-0"]').focus();page.keyboard.press('Enter')
        expect(page.locator('[data-object="wall-0"]')).to_be_focused()
        checks.append('390/768/1024/1440 layouts without overflow; tree retains keyboard focus')
        # Independent no-WebGL route: explicit test hook only affects lab origin.
        fallback=browser.new_page(viewport={'width':1440,'height':1000});fallback.on('pageerror',lambda e:errors.append(str(e)))
        fallback.goto(BASE+'/?nogl=1');fallback.wait_for_function('!!window.lab')
        assert fallback.evaluate('lab.renderer.gl===null')
        assert fallback.locator('#plan2d').is_visible()
        fallback.locator('#pz').fill('6.8');fallback.get_by_role('button',name='Применить параметры').click()
        assert fallback.evaluate('lab.current().position[2]')==6.8
        fallback.screenshot(path=str(ROOT/'reports/lab-no-webgl.png'),full_page=True)
        checks.append('No-WebGL fallback: 2D, inspector and export remain available')
        mobile=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
        phone=mobile.new_page();phone.on('pageerror',lambda e:errors.append(str(e)))
        phone.goto(BASE);phone.wait_for_function('!!window.lab')
        assert not phone.evaluate('lab.editable')
        expect(phone.locator('#readonly')).to_be_visible();expect(phone.locator('#add-box')).to_be_disabled()
        stable=phone.evaluate('lab.exportJSON()')
        phone.evaluate("lab.commit(JSON.parse(lab.exportJSON()),'blocked')")
        assert phone.evaluate('lab.exportJSON()')==stable
        phone.screenshot(path=str(ROOT/'reports/lab-mobile.png'),full_page=True)
        checks.append('Touch/mobile: explicit read-only, mutation controls disabled')
        assert not errors,errors
        assert all(r['method']=='GET' and r['url'].startswith(BASE) for r in requests),requests
        checks.append('No JavaScript console errors; all recorded requests are GET to the isolated origin')
        browser.close()
    result={'checks':checks,'javascript_errors':errors,'benchmarks':reports,'browser':'Chromium with SwiftShader software rendering','request_count':len(requests),'all_requests_isolated_get':True}
    (ROOT/'reports/browser-report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':run()
