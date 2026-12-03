"""Additional real-pointer tests, all axes; synthetic lab only."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    b=p.chromium.launch(args=['--use-angle=swiftshader','--enable-unsafe-swiftshader'])
    page=b.new_page(viewport={'width':1600,'height':1050});page.goto('http://127.0.0.1:8002');page.wait_for_function('!!window.lab')
    checks=[]
    for tool,key in [('move','position'),('rotate','rotation'),('scale','size')]:
        for axis in range(3):
            page.evaluate("lab.select('box-0')")
            original=page.evaluate('lab.exportJSON()')
            page.locator(f'[name=tool][value={tool}]').check()
            page.wait_for_function('(tool)=>document.querySelector("#gizmo").dataset.mode===tool',arg=tool)
            page.wait_for_function('() => document.querySelector("#gizmo").dataset.selected==="box-0"')
            point=page.evaluate('''axis=>{const e=document.querySelector(`#gizmo [data-axis="${axis}"] .axis-hit`);for(const f of [.76,.9,.6,.4,.2,.1]){const p=e.getPointAtLength(e.getTotalLength()*f),q=new DOMPoint(p.x,p.y).matrixTransform(e.getScreenCTM());if(document.elementFromPoint(q.x,q.y)?.closest('[data-axis]')?.dataset.axis===String(axis))return {x:q.x,y:q.y};}return null;}''',axis)
            assert point,(tool,axis)
            old=page.evaluate(f'lab.current().{key}')
            page.mouse.move(point['x'],point['y']);page.mouse.down()
            assert page.evaluate('lab.drag?.axis')==axis,(tool,axis,point,page.evaluate('({axis:lab.drag?.axis,selected:lab.selected})'))
            page.mouse.move(point['x']+39,point['y']-33,steps=6);page.mouse.up()
            new=page.evaluate(f'lab.current().{key}')
            assert new!=old,(tool,axis,old,new)
            page.locator('#undo').click();assert page.evaluate('lab.exportJSON()')==original
            checks.append({'mode':tool,'axis':'XYZ'[axis],'pointer_changed_data':True,'undo_exact':True})
    # Pointer cancellation must not silently commit a partial edit.
    page.locator('[name=tool][value=move]').check();page.wait_for_function('() => document.querySelector("#gizmo").dataset.mode==="move"')
    original=page.evaluate('lab.exportJSON()')
    page.evaluate("lab.startDrag('move',0,{clientX:500,clientY:500});lab.updateDrag({clientX:540,clientY:500});")
    page.keyboard.press('Escape');assert page.evaluate('lab.exportJSON()')==original
    checks.append({'escape_cancels_transaction':True})
    # Invalid inspector edits do not alter geometry or history.
    page.locator('#sx').fill('-1');page.get_by_role('button',name='Применить параметры').click();assert page.evaluate('lab.exportJSON()')==original
    checks.append({'native_numeric_validation_preserves_scene':True})
    b.close()
(ROOT/'reports/axes-report.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2))
print(json.dumps(checks,ensure_ascii=False,indent=2))
