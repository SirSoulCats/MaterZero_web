"""Package 02 real-pointer UI tests plus persistence and resilience."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
checks=[];errors=[]
with sync_playwright() as p:
 b=p.chromium.launch(args=['--use-angle=swiftshader','--enable-unsafe-swiftshader'])
 page=b.new_page(viewport={'width':1800,'height':1200})
 page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept())
 page.goto('http://127.0.0.1:8002');page.wait_for_function('!!window.lab')
 def run(s):return page.evaluate(s)
 def pt(x,y):return run(f'''() => {{const p=lab.renderer.planPoint([{x},{y}]);const r=document.querySelector('#plan2d').getBoundingClientRect();return [r.x+p[0],r.y+p[1]];}}''')
 def click(x,y,shift=False):
  q=pt(x,y)
  if shift:page.keyboard.down('Shift')
  page.mouse.click(*q)
  if shift:page.keyboard.up('Shift')
 def tool(s):page.locator('#draw-tool').select_option(s)
 # Blank scene through the real import API, no shared main data.
 run("lab.importJSON(JSON.stringify({schema:'mz-spatial-lab/2',name:'QA',units:'m',axes:'XY-plan / Z-up',objects:[]}));lab.renderer.planCamera={x:0,y:0,scale:22};lab.renderer.request()")
 # Rectangle pointer gesture -> actual hollow room.
 tool('room-rect');q=pt(-10,-5);end=pt(-4,0);page.mouse.move(*q);page.mouse.down();page.mouse.move(*end,steps=5);page.mouse.up()
 assert run("lab.current().kind==='room'&&lab.current().outline.length===4")
 assert run('lab.renderer.entries[0].triangles.length>12')
 room=run('lab.selected');checks.append('Pointer rectangle creates hollow room floor+walls at active base Z')
 # Six-point L contour, keyboard finish.
 tool('prism-poly')
 for x,y in [(1,-5),(7,-5),(7,-3),(4,-3),(4,0),(1,0)]:click(x,y)
 page.keyboard.press('Enter');assert run("lab.current().kind==='prism'&&lab.current().outline.length===6")
 prism=run('lab.selected');checks.append('Concave six-point contour -> solid prism; Enter commits')
 # Invalid crossing rejected atomically.
 old=run('lab.exportJSON()');tool('room-poly')
 for x,y in [(-2,2),(2,6),(-2,6),(2,2)]:click(x,y)
 page.keyboard.press('Enter');assert run('lab.exportJSON()')==old
 page.keyboard.press('Escape');assert run('lab.renderer.draft===null')
 checks.append('Self-crossing contour rejected without mutation; Escape clears draft')
 # Keyboard alternative creates at view center.
 tool('room-rect');page.locator('#create-center').click();assert run("lab.current().kind==='room'")
 page.locator('#undo').click();checks.append('Native-button creation alternative, no pointer drawing required')
 # Five primitives via palette.
 for kind in ['box','slab','ramp','cylinder','sphere']:
  page.locator('#primitive-kind').select_option(kind);page.locator('#add-primitive').click();assert run('lab.current().kind')==kind
 checks.append('All five palette primitives create shared CPU/GPU geometry')
 # Marker types, click placement, editable label/note/link/color independent of tag.
 for i,kind in enumerate(['entry','exit','loot','enemy','goal','passage','note']):
  tool('marker');page.locator('#new-marker-type').select_option(kind);click(-9+i*2,6)
  assert run('lab.current().markerType')==kind
 marker=run('lab.selected')
 page.locator('#name').fill('Проверочное указание');page.locator('#marker-note').fill('Текст блока: без AI и наград');page.locator('#marker-target').select_option(room);page.locator('#object-color').fill('#ff0066');page.locator('#object-tag').fill('Произвольная метка');page.locator('#inspector-form button[type=submit]').click()
 assert run('lab.current().targetId')==room
 assert run("lab.current().color==='#ff0066'&&lab.current().tag==='Произвольная метка'")
 checks.append('Seven marker types + text, label, optional object link and independent individual color')
 # Real Shift-click selection in empty scene areas.
 tool('select');click(-7,-2);click(2,-4,True)
 assert set(run('[...lab.whitebox.ids]'))=={room,prism}
 old=run('lab.exportJSON()');n=run('lab.store.undoStack.length')
 page.locator('#dx').fill('1.25');page.locator('#dy').fill('-2');page.locator('#dz').fill('.5');page.locator('#group-form button[type=submit]').click()
 assert run('lab.store.undoStack.length')==n+1
 after=run('JSON.parse(lab.exportJSON())');before=json.loads(old)
 for o in before['objects']:
  new=next(x for x in after['objects'] if x['id']==o['id'])
  expected=[v+d for v,d in zip(o['position'],[1.25,-2,.5])] if o['id'] in [room,prism] else o['position']
  assert new['position']==expected
 page.locator('#undo').click();assert run('lab.exportJSON()')==old
 page.locator('#redo').click();assert run('JSON.parse(lab.exportJSON())')==after
 page.locator('#undo').click();checks.append('Shift-click add + exact group ΔXYZ; one Undo/Redo preserves every object')
 page.locator('#group-color').fill('#3388ff');page.locator('#apply-group-color').click();assert run("lab.store.scene.objects.filter(o=>lab.whitebox.ids.has(o.id)).every(o=>o.color==='#3388ff')")
 page.locator('#undo').click();assert run('lab.exportJSON()')==old
 checks.append('Group color is one exact undo operation')
 # Group pointer XY same delta; preserve Z; Escape before release.
 q=pt(-7,-2);page.mouse.move(*q);page.mouse.down();page.mouse.move(q[0]+44,q[1]-22,steps=5)
 current=run('lab.store.scene.objects');assert current!=before['objects']
 for o in before['objects']:
  new=next(x for x in current if x['id']==o['id'])
  if o['id'] in [room,prism]:assert new['position']==[o['position'][0]+2,o['position'][1]+1,o['position'][2]]
 page.keyboard.press('Escape');page.mouse.up();assert run('lab.exportJSON()')==old
 page.mouse.move(*q);page.mouse.down();page.mouse.move(q[0]+44,q[1]-22,steps=5);page.mouse.up()
 assert run('lab.store.undoStack.length')==n+1
 page.locator('#undo').click();assert run('lab.exportJSON()')==old
 checks.append('Real group XY pointer move preserves relative offsets/Z; Escape rolls back; release = one Undo')
 # Shift remove then marquee: full containment; hidden and locked must not be captured.
 click(2,-4,True);assert run('lab.whitebox.ids.size')==1
 run(f"() => {{const n=JSON.parse(lab.exportJSON());n.objects.find(o=>o.id==='{prism}').locked=true;n.objects.find(o=>o.kind==='sphere').visible=false;lab.importJSON(JSON.stringify(n));lab.whitebox.select(null);}}")
 q=pt(-12,8);end=pt(11,-8);page.keyboard.down('Shift');page.mouse.move(*q);page.mouse.down();page.mouse.move(*end,steps=8);page.mouse.up();page.keyboard.up('Shift')
 assert run('lab.whitebox.ids.size')>1
 assert run('lab.store.scene.objects.filter(o=>lab.whitebox.ids.has(o.id)).every(o=>o.visible&&!o.locked)')
 checks.append('Shift-click removes; Shift-marquee selects contained objects excluding hidden/locked')
 # Plan picks a raised primitive that slice misses.
 run("() => {const n=JSON.parse(lab.exportJSON());const o=n.objects.find(o=>o.kind==='box');o.position=[9,4,6];lab.importJSON(JSON.stringify(n));lab.whitebox.select(null);lab.renderer.section=5.2;}")
 click(9,4);assert run("lab.current().kind==='box'")
 page.locator('[name=plan-mode][value=section]').check();assert run("lab.renderer.candidates(...lab.renderer.planPoint([9,4])).length===0")
 page.locator('[name=plan-mode][value=plan]').check();checks.append('Raised object pickable in editable plan although not intersecting section; projections separate')
 # New schema round trip and GPU loss/restore preserve all CPU data.
 stable=run('lab.exportJSON()');run('lab.importJSON(lab.exportJSON())');assert run('lab.exportJSON()')==stable
 assert run('lab.loseContext()');page.wait_for_function('lab.renderer.lost');run('lab.restoreContext()');page.wait_for_function('!lab.renderer.lost');assert run('lab.exportJSON()')==stable
 checks.append('v02 exact JSON round trip + WebGL context restore with all new kinds')
 # Marker link cleared when target deleted; undo restores both.
 run(f"lab.select('{room}')");stable=run('lab.exportJSON()');page.locator('#delete').click();assert run(f"lab.store.scene.objects.find(o=>o.id==='{marker}').targetId===''")
 page.locator('#undo').click();assert run('lab.exportJSON()')==stable
 checks.append('Deleting spatial target clears marker link; Undo restores target + link atomically')
 page.screenshot(path=str(ROOT/'reports/whitebox-02-desktop.png'),full_page=True)
 # Forced noGL supports new object plan and selection.
 no=b.new_page(viewport={'width':1500,'height':1050});no.on('pageerror',lambda e:errors.append(str(e)));no.goto('http://127.0.0.1:8002/?nogl=1');no.wait_for_function('!!window.lab');no.evaluate('(s)=>lab.importJSON(s)',stable);assert no.evaluate('!lab.renderer.gl&&lab.renderer.entries.some(e=>e.o.kind==="room")');no.close()
 checks.append('Forced no-WebGL fallback renders v02 CPU scene in editable 2D')
 mobile=b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True);mobile.goto('http://127.0.0.1:8002');mobile.wait_for_function('!!window.lab');assert mobile.evaluate('!lab.editable');assert mobile.locator('#create-center').is_disabled();assert mobile.locator('#add-primitive').is_disabled();mobile.close()
 checks.append('Mobile view-only disables new creation tools')
 assert not errors,errors
 checks.append('No JavaScript page errors')
 b.close()
(ROOT/'reports/whitebox-browser-02.json').write_text(json.dumps({'checks':checks,'errors':errors},ensure_ascii=False,indent=2))
print(json.dumps(checks,ensure_ascii=False,indent=2))
