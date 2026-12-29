// MWG forms/forms: native labelled controls, explicit save, server validation.
// MWG accessibility/accessibility: aria-pressed node toggles, keyboard (arrows) node movement, visible focus.
// 2D-планировщик локаций — PLAN_2D_PLANNER §2–§7 (P0): слои→Data Layers, метрика, проверки gp-03, экспорт UE5.9.
import {post,toast} from './app.js';
const root=document.querySelector('#board-app');
if(root){
 const $=s=>document.querySelector(s),canvas=$('#board-canvas');
 const types={entry:'ВХОД',goal:'ЦЕЛЬ',extraction:'ЭВАКУАЦИЯ',threat:'УГРОЗА',loot:'НАГРАДА',anomaly:'АНОМАЛИЯ',anchor:'ЯКОРЬ',cover:'УКРЫТИЕ',npc:'ПЕРСОНАЖ',note:'ЗАМЕТКА'};
 const typeAliases={danger:'threat',exit:'extraction'};
 const layers=['Surface','Underground','Iznanka','Spawn','Nav','Meta'];
 const requiresList=['none','key','zenit','filter'];
 const edgeKinds=['primary','secondary','conditional'];
 let board=normalizeBoard(JSON.parse(JSON.parse($('#board-data').textContent)));
 let revision=Number(root.dataset.revision);let selected=null,dirty=false,problemNodes=new Set();
 const hiddenLayers=new Set();
 const ns='http://www.w3.org/2000/svg',clamp=(v,max)=>Math.min(max,Math.max(0,Math.round(Number(v)||0)));
 const scale=()=>Number(board.scale_cm_per_px)||10;
 const meters=v=>Math.round(v*scale()/100*10)/10;
 const current=()=>board.nodes.find(n=>n.id===selected);
 const byId=id=>board.nodes.find(n=>n.id===id);
 function normalizeBoard(raw){
   const out={schema:2,nodes:[],edges:[],scale_cm_per_px:10};
   if(!raw||typeof raw!=='object')return out;
   const s=Number(raw.scale_cm_per_px);if(s>=1&&s<=100)out.scale_cm_per_px=s;
   if(Array.isArray(raw.nodes))out.nodes=raw.nodes.filter(n=>n&&typeof n.id==='string').map(n=>{
     const type=typeAliases[n.type]||n.type;
     return {id:n.id,label:String(n.label||types[type]||'Узел'),type:types[type]?type:'note',
       x:Number(n.x)||0,y:Number(n.y)||0,
       layer:layers.includes(n.layer)?n.layer:'Surface',
       z:Number.isFinite(Number(n.z))?Number(n.z):0,
       area_m2:Number.isFinite(Number(n.area_m2))&&Number(n.area_m2)>=0?Number(n.area_m2):null,
       requires:requiresList.includes(n.requires)?n.requires:'none'};
   });
   const ids=new Set(out.nodes.map(n=>n.id));
   if(Array.isArray(raw.edges))out.edges=raw.edges.filter(e=>e&&ids.has(e.from)&&ids.has(e.to)&&e.from!==e.to).map(e=>{
     const kind=edgeKinds.includes(e.kind)?e.kind:'primary';
     return {from:e.from,to:e.to,kind,requires:kind==='conditional'&&requiresList.includes(e.requires)?e.requires:'none'};
   });
   return out;
 }
 function changed(){dirty=true;$('#board-status').textContent='Есть несохранённые изменения';}
 function visibleNode(n){return n&&!hiddenLayers.has(n.layer);}
 function edges(){
   const svg=$('#board-edges');svg.replaceChildren();
   for(const edge of board.edges){
     const a=byId(edge.from),b=byId(edge.to);if(!visibleNode(a)||!visibleNode(b))continue;
     const l=document.createElementNS(ns,'line');
     l.setAttribute('x1',a.x+75);l.setAttribute('y1',a.y+32);l.setAttribute('x2',b.x+75);l.setAttribute('y2',b.y+32);
     l.setAttribute('class','board-edge kind-'+edge.kind+(problemNodes.has(edge.from)||problemNodes.has(edge.to)?' problem':''));
     if(edge.kind==='conditional')l.setAttribute('stroke-dasharray','6 4');
     svg.append(l);
   }
 }
 function adjacency(edgeOk){
   const graph=new Map(board.nodes.map(n=>[n.id,new Set()]));
   for(const e of board.edges){if(!edgeOk(e))continue;graph.get(e.from)?.add(e.to);graph.get(e.to)?.add(e.from);}
   return graph;
 }
 function reachable(from,to,edgeOk){
   if(!from||!to)return false;
   const graph=adjacency(edgeOk),seen=new Set([from]),queue=[from];
   while(queue.length){const cur=queue.shift();if(cur===to)return true;for(const next of graph.get(cur)||[]){if(!seen.has(next)){seen.add(next);queue.push(next);}}}
   return seen.has(to);
 }
 function reachableSet(from,edgeOk){
   const graph=adjacency(edgeOk),seen=new Set([from]),queue=[from];
   while(queue.length){const cur=queue.shift();for(const next of graph.get(cur)||[]){if(!seen.has(next)){seen.add(next);queue.push(next);}}}
   return seen;
 }
 function findPath(from,to,edgeOk,removed){
   const graph=new Map(board.nodes.map(n=>[n.id,[]]));
   for(const e of board.edges){if(!edgeOk(e))continue;const key=e.from<e.to?e.from+'|'+e.to:e.to+'|'+e.from;if(removed.has(key))continue;graph.get(e.from)?.push(e.to);graph.get(e.to)?.push(e.from);}
   const prev=new Map([[from,null]]),queue=[from];
   while(queue.length){const cur=queue.shift();if(cur===to)break;for(const next of graph.get(cur)||[]){if(!prev.has(next)){prev.set(next,cur);queue.push(next);}}}
   if(!prev.has(to))return null;
   const path=[],used=new Set();let cur=to;
   while(cur!==null&&cur!==undefined){path.push(cur);const p=prev.get(cur);if(p!==null&&p!==undefined){used.add(cur<p?cur+'|'+p:p+'|'+cur);}cur=p;}
   return used;
 }
 function validateBoard(){
   const problems=[],bad=new Set();
   const firstOfType=t=>board.nodes.find(n=>n.type===t);
   const entry=firstOfType('entry'),goal=firstOfType('goal'),extraction=firstOfType('extraction');
   if(!entry)problems.push('Нет узла «Вход» (entry).');
   if(!goal)problems.push('Нет узла «Цель» (goal).');
   if(!extraction)problems.push('Нет узла «Эвакуация» (extraction).');
   const baseOk=e=>e.kind!=='conditional'&&e.requires==='none'&&(byId(e.from)?.requires||'none')==='none'&&(byId(e.to)?.requires||'none')==='none';
   const anyOk=()=>true;
   function routeCheck(a,b,label){
     if(!a||!b)return;
     if(!reachable(a.id,b.id,baseOk)){problems.push(`Нет базового маршрута ${label} без гейтов (primary/secondary, без ключа/ЗЕНИТ/фильтра).`);bad.add(a.id);bad.add(b.id);return;}
     const first=findPath(a.id,b.id,baseOk,new Set());
     if(first&&!findPath(a.id,b.id,baseOk,first)){problems.push(`Нужен минимум второй маршрут ${label} в базовом графе (контракт gp-03).`);bad.add(a.id);bad.add(b.id);}
   }
   routeCheck(entry,goal,'вход→цель');
   routeCheck(goal,extraction,'цель→эвакуация');
   if(entry){
     const seen=reachableSet(entry.id,anyOk);
     for(const n of board.nodes){if(!seen.has(n.id)){problems.push(`Узел «${n.label}» недостижим из входа.`);bad.add(n.id);}}
   }
   const anchors=board.nodes.filter(n=>n.type==='anchor');
   for(const n of board.nodes.filter(n=>n.type==='threat')){
     const covered=anchors.some(a=>{const dx=(a.x-n.x)*scale()/100,dy=(a.y-n.y)*scale()/100;return Math.hypot(dx,dy)<=30;});
     if(!covered){problems.push(`Угроза «${n.label}» без якоря в радиусе 30 м.`);bad.add(n.id);}
   }
   if(extraction){
     const seen=reachableSet(extraction.id,anyOk);
     for(const n of board.nodes.filter(n=>n.layer==='Iznanka')){if(!seen.has(n.id)){problems.push(`Узел Изнанки «${n.label}» не связан с эвакуацией.`);bad.add(n.id);}}
   }
   return {problems,bad};
 }
 function paintProblems(){
   const {problems,bad}=validateBoard();problemNodes=bad;edges();
   document.querySelectorAll('.board-node').forEach(el=>el.classList.toggle('problem',bad.has(el.id)));
   const list=$('#board-problems');list.replaceChildren();
   if(!problems.length){const li=document.createElement('li');li.textContent='Проблем не найдено.';list.append(li);}
   for(const text of problems){const li=document.createElement('li');li.textContent=text;list.append(li);}
 }
 function updatePosition(n){
   const el=document.getElementById(n.id);if(el)el.style.transform=`translate(${n.x}px, ${n.y}px)`;
   if(n.id===selected){$('#node-x').value=n.x;$('#node-y').value=n.y;inspector();}
   edges();
 }
 function inspector(){
   const n=current();
   ['#node-label','#node-x','#node-y','#node-type-edit','#node-layer-edit','#node-z','#node-area','#node-requires','#node-delete'].forEach(s=>$(s).disabled=!n);
   $('#node-label').value=n?.label||'';$('#node-x').value=n?.x??'';$('#node-y').value=n?.y??'';
   $('#node-type-edit').value=n?.type||'entry';$('#node-layer-edit').value=n?.layer||'Surface';
   $('#node-z').value=n?.z??'';$('#node-area').value=n?.area_m2??'';$('#node-requires').value=n?.requires||'none';
   $('#node-meters').textContent=n?`Метры: ${meters(n.x)} × ${meters(n.y)} м · слой ${n.layer} · этаж z=${n.z}`:'Метры: —';
 }
 function select(id){
   selected=id;document.querySelectorAll('.board-node').forEach(el=>{const on=el.id===id;el.classList.toggle('selected',on);el.setAttribute('aria-pressed',String(on));});inspector();
 }
 function connectionControls(){
   for(const key of ['#edge-from','#edge-to']){
     const sel=$(key),old=sel.value;sel.replaceChildren();
     board.nodes.forEach(n=>{const o=document.createElement('option');o.value=n.id;o.textContent=n.label;sel.append(o);});
     if(board.nodes.some(n=>n.id===old))sel.value=old;
   }
   const list=$('#edge-list');list.replaceChildren();
   board.edges.forEach((edge,i)=>{
     const row=document.createElement('div');row.className='edge-row';
     const text=document.createElement('span');
     const a=byId(edge.from)?.label||'?',b=byId(edge.to)?.label||'?';
     text.textContent=`${a} ↔ ${b} · ${edge.kind}${edge.kind==='conditional'?' ('+edge.requires+')':''}`;
     const del=document.createElement('button');del.type='button';del.textContent='×';del.setAttribute('aria-label','Удалить связь '+text.textContent);
     del.addEventListener('click',()=>{board.edges.splice(i,1);changed();edges();connectionControls();paintProblems();});
     row.append(text,del);list.append(row);
   });
 }
 function render(){
   const container=$('#board-nodes');container.replaceChildren();$('#board-empty').hidden=board.nodes.length>0;
   board.nodes.forEach(n=>{
     if(!visibleNode(n))return;
     const el=document.createElement('button');el.type='button';el.className='board-node';el.dataset.type=n.type;el.dataset.layer=n.layer;el.id=n.id;
     el.style.transform=`translate(${n.x}px, ${n.y}px)`;
     el.setAttribute('aria-label',types[n.type]+': '+n.label+'. Перемещайте стрелками.');
     el.setAttribute('aria-pressed',String(n.id===selected));
     const type=document.createElement('small'),label=document.createElement('span');type.textContent=types[n.type]+' · '+n.layer;label.textContent=n.label;el.append(type,label);
     el.addEventListener('click',()=>select(n.id));el.addEventListener('focus',()=>select(n.id));
     let drag=null;
     el.addEventListener('pointerdown',e=>{if(e.button!==0)return;select(n.id);el.focus({preventScroll:true});drag={x:e.clientX,y:e.clientY,nx:n.x,ny:n.y};el.setPointerCapture(e.pointerId);});
     el.addEventListener('pointermove',e=>{if(!drag)return;const nx=clamp(drag.nx+e.clientX-drag.x,1040),ny=clamp(drag.ny+e.clientY-drag.y,700);if(nx!==n.x||ny!==n.y){n.x=nx;n.y=ny;updatePosition(n);changed();}});
     const finish=()=>{if(drag){drag=null;paintProblems();}};el.addEventListener('pointerup',finish);el.addEventListener('pointercancel',finish);
     el.addEventListener('keydown',e=>{
       const delta={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
       if(delta){e.preventDefault();const step=e.shiftKey?50:10;n.x=clamp(n.x+delta[0]*step,1040);n.y=clamp(n.y+delta[1]*step,700);changed();updatePosition(n);paintProblems();}
     });
     container.append(el);
   });
   edges();connectionControls();paintProblems();select(selected);
 }
 function newNode(label,type,x,y,layer){return {id:'n-'+crypto.getRandomValues(new Uint32Array(2)).join('-'),label,type,x,y,layer:layer||$('#node-layer').value||'Surface',z:0,area_m2:null,requires:'none'};}
 // Панель слоёв: видимость (узел всегда ровно в одном слое).
 const toggles=$('#layer-toggles');
 layers.forEach(layer=>{
   const wrap=document.createElement('label');const box=document.createElement('input');box.type='checkbox';box.checked=true;box.value=layer;
   box.addEventListener('change',()=>{if(box.checked)hiddenLayers.delete(layer);else hiddenLayers.add(layer);render();});
   const text=document.createElement('span');text.textContent=layer;wrap.append(box,text);toggles.append(wrap);
 });
 $('#board-scale').value=board.scale_cm_per_px;
 $('#board-scale').addEventListener('change',e=>{
   const v=Number(e.target.value);if(!(v>=1&&v<=100)){toast('Масштаб: 1–100 см/пиксель');e.target.value=board.scale_cm_per_px;return;}
   board.scale_cm_per_px=v;changed();inspector();paintProblems();
 });
 $('#node-add').addEventListener('click',()=>{
   if(board.nodes.length>=200)return toast('Лимит 200 узлов');
   const type=$('#node-type').value,n=newNode(types[type],type,60+(board.nodes.length%5)*185,70+Math.floor(board.nodes.length/5)%6*105);
   board.nodes.push(n);selected=n.id;changed();render();document.getElementById(n.id)?.focus();
 });
 $('#node-label').addEventListener('input',e=>{const n=current();if(!n)return;n.label=e.target.value||types[n.type];const el=document.getElementById(n.id);if(el){el.querySelector('span').textContent=n.label;el.setAttribute('aria-label',types[n.type]+': '+n.label+'. Перемещайте стрелками.');}connectionControls();changed();});
 $('#node-type-edit').addEventListener('change',e=>{const n=current();if(!n)return;n.type=e.target.value;if(n.type==='note')n.layer='Meta';changed();render();});
 $('#node-layer-edit').addEventListener('change',e=>{const n=current();if(!n)return;n.layer=e.target.value;changed();render();});
 $('#node-z').addEventListener('change',e=>{const n=current();if(!n)return;const v=Number(e.target.value);n.z=Number.isFinite(v)?Math.min(100,Math.max(-10,v)):0;e.target.value=n.z;changed();inspector();});
 $('#node-area').addEventListener('change',e=>{const n=current();if(!n)return;const v=Number(e.target.value);n.area_m2=e.target.value===''||!Number.isFinite(v)||v<0?null:v;e.target.value=n.area_m2??'';changed();});
 $('#node-requires').addEventListener('change',e=>{const n=current();if(!n)return;n.requires=e.target.value;changed();paintProblems();});
 for(const [s,axis,max] of [['#node-x','x',1040],['#node-y','y',700]])$(s).addEventListener('change',e=>{const n=current();if(!n)return;n[axis]=clamp(e.target.value,max);updatePosition(n);changed();paintProblems();});
 $('#node-delete').addEventListener('click',()=>{const n=current();if(!n||!confirm('Удалить узел «'+n.label+'» и его связи? Изменение запишется только после сохранения схемы.'))return;board.nodes=board.nodes.filter(x=>x.id!==n.id);board.edges=board.edges.filter(e=>e.from!==n.id&&e.to!==n.id);selected=null;changed();render();});
 $('#edge-kind').addEventListener('change',e=>{$('#edge-requires').disabled=e.target.value!=='conditional';});
 $('#edge-add').addEventListener('click',()=>{
   const from=$('#edge-from').value,to=$('#edge-to').value;if(!from||!to||from===to)return toast('Выберите два разных узла');
   if(board.edges.some(e=>(e.from===from&&e.to===to)||(e.from===to&&e.to===from)))return toast('Такая связь уже существует');
   if(board.edges.length>=500)return toast('Лимит 500 связей');
   const kind=$('#edge-kind').value,requires=kind==='conditional'?$('#edge-requires').value:'none';
   if(kind==='conditional'&&requires==='none')return toast('Для условной связи укажите требование');
   board.edges.push({from,to,kind,requires});changed();edges();connectionControls();paintProblems();
 });
 $('#board-restore')?.addEventListener('click',async()=>{
   if(!confirm('Загрузить выбранную редакцию в редактор? Несохранённые изменения схемы будут заменены.'))return;
   try{const r=await fetch('/api/boards/'+root.dataset.entity+'/history/'+$('#board-history').value);if(!r.ok)throw new Error('Не удалось загрузить редакцию');board=normalizeBoard((await r.json()).board);selected=null;changed();render();toast('Редакция загружена. Нажмите «Сохранить схему», чтобы записать её.');}catch(e){toast(e.message);}
 });
 $('#board-save').addEventListener('click',async()=>{
   const button=$('#board-save');button.disabled=true;const sent=JSON.stringify(board);
   try{const result=await post('/api/boards/'+root.dataset.entity,{revision,board:JSON.parse(sent)});revision=result.revision;dirty=JSON.stringify(board)!==sent;$('#board-status').textContent=dirty?'Сохранено, но есть новые изменения':'Сохранена редакция '+revision;toast('Схема сохранена на диске');}catch(e){toast(e.message);}finally{button.disabled=false;}
 });
 function schema2(){
   return {schema:2,entity:root.dataset.entity,revision,scale_cm_per_px:board.scale_cm_per_px,layers:nodesLayers(),
     nodes:board.nodes.map(n=>({...n,x_m:meters(n.x),y_m:meters(n.y),x_cm:Math.round(n.x*scale()),y_cm:Math.round(n.y*scale())})),edges:board.edges};
 }
 function nodesLayers(){return layers;}
 $('#board-export').addEventListener('click',()=>{
   const blob=new Blob([JSON.stringify(schema2(),null,2)],{type:'application/json'});
   const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=root.dataset.entity+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
 });
 $('#board-export-ue').addEventListener('click',async()=>{
   if(dirty&&!confirm('Есть несохранённые изменения. Export → UE5.9 выгружает сохранённую редакцию. Продолжить?'))return;
   try{const r=await post('/api/boards/'+root.dataset.entity+'/export',{});toast(`Export → UE5.9: ${r.files.length} файлов в ${r.directory} (редакция ${r.revision})`);}catch(e){toast(e.message);}
 });
 $('#board-example').addEventListener('click',()=>{
   if(board.nodes.length&&!confirm('Заменить текущую схему пробной? Сначала экспортируйте её, если она нужна.'))return;
   const entry=newNode('ДЕМО · Вход','entry',70,320,'Surface'),goal=newNode('ДЕМО · Объект CT1','goal',510,180,'Surface'),
     threat=newNode('ДЕМО · Угроза','threat',290,320,'Surface'),anchor=newNode('ДЕМО · Якорь','anchor',290,420,'Surface'),
     loot=newNode('ДЕМО · Обход / лут','loot',510,450,'Surface'),exitNode=newNode('ДЕМО · Эвакуация','extraction',850,320,'Surface');
   board={nodes:[entry,threat,anchor,goal,loot,exitNode],scale_cm_per_px:board.scale_cm_per_px,edges:[
     {from:entry.id,to:threat.id,kind:'primary',requires:'none'},{from:threat.id,to:goal.id,kind:'primary',requires:'none'},
     {from:entry.id,to:loot.id,kind:'secondary',requires:'none'},{from:loot.id,to:goal.id,kind:'secondary',requires:'none'},
     {from:goal.id,to:exitNode.id,kind:'primary',requires:'none'},{from:loot.id,to:exitNode.id,kind:'secondary',requires:'none'}]};
   selected=null;changed();render();toast('Пробная схема, НЕ канон. Не сохранена до нажатия кнопки.');
 });
 addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue='';}});
 render();
}
