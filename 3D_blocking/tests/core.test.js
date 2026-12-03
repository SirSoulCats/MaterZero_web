import test from 'node:test';
import assert from 'node:assert/strict';
import {demo,validate,Store,clone,object,stressScene} from '../model.js';
import {mesh,slice,volume,bounds} from '../geometry.js';
import {rotate,rayTriangle,world} from '../math.js';
const almost=(a,b,eps=1e-7)=>assert.ok(Math.abs(a-b)<eps,`${a} != ${b}`);
const rayHits=(obj,origin,dir)=>mesh(obj).triangles.map(t=>rayTriangle(origin,dir,...t)).filter(t=>t!==null);

test('demo: 11 valid objects; exact JSON round trip',()=>{const a=demo();assert.equal(a.objects.length,11);assert.deepEqual(validate(JSON.parse(JSON.stringify(a))),a);});
test('all demo geometry is finite and nondegenerate',()=>{for(const o of demo().objects){for(const t of mesh(o).triangles){assert.ok(t.flat().every(Number.isFinite));assert.ok(t.length===3);}assert.ok(volume(mesh(o).triangles)>0);}});
test('box analytical volume, also after XYZ rotation + translation',()=>{const o=object('a','a','box',[2,3,4],[2,3,5],'#abcdef');almost(volume(mesh(o).triangles),30);o.rotation=[25,-37,73];almost(volume(mesh(o).triangles),30);});
test('wall opening removes real volume, not paint overlay',()=>{const o=demo().objects.find(o=>o.kind==='wall'),[w,d,h]=o.size;almost(volume(mesh(o).triangles),(w*h-o.opening.width*o.opening.height)*d);const x=o.position[0]+o.opening.offset,z=o.position[2]+1;assert.equal(rayHits(o,[x,-20,z],[0,1,0]).length,0);assert.ok(rayHits(o,[o.position[0]-2.5,-20,z],[0,1,0]).length>0);});
test('floor has a real shaft hole and exact volume',()=>{const o=demo().objects[1],[w,d,h]=o.size;almost(volume(mesh(o).triangles),(w*d-o.hole.width*o.hole.depth)*h);assert.equal(rayHits(o,[0,0,20],[0,0,-1]).length,0);assert.ok(rayHits(o,[6,0,20],[0,0,-1]).length>0);});
test('ramp analytical wedge volume',()=>{const o=demo().objects.find(o=>o.kind==='ramp'),[w,d,h]=o.size;almost(volume(mesh(o).triangles),w*d*(h+.18)/2);});
test('horizontal section uses transformed geometry',()=>{const o=object('tilt','tilt','box',[0,0,0],[4,2,2],'#abcdef');o.rotation=[0,45,0];const seg=slice(mesh(o).triangles,.7);assert.ok(seg.length>0);for(const line of seg)for(const p of line)almost(p[2],.7);assert.equal(slice(mesh(o).triangles,20).length,0);});
test('ray picking is depth ordered and respects a rotated object',()=>{const a=object('a','a','box',[0,0,0],[2,2,2],'#abcdef');a.rotation=[0,0,45];const distances=rayHits(a,[0,-10,1],[0,1,0]);almost(Math.min(...distances),10-Math.sqrt(2));});
test('XYZ rotation is Z-up and preserves lengths',()=>{const p=rotate([2,0,0],[0,0,90]);almost(p[0],0);almost(p[1],2);almost(p[2],0);});
test('store undo/redo exact object and scene data',()=>{const s=new Store(),old=clone(s.scene),next=clone(s.scene);next.objects[0].position[2]=1;s.commit(next,'move');assert.equal(s.undoStack.length,1);s.undo();assert.deepEqual(s.scene,old);s.redo();assert.deepEqual(s.scene,next);});
test('rejected operation is atomic',()=>{const s=new Store(),old=JSON.stringify(s.scene),next=clone(s.scene);next.objects[0].size[0]=-1;assert.throws(()=>s.commit(next,'bad'));assert.equal(JSON.stringify(s.scene),old);assert.equal(s.undoStack.length,0);});
test('duplicate ids rejected',()=>{const a=demo();a.objects[1].id=a.objects[0].id;assert.throws(()=>validate(a));});
test('NaN/Infinity rejected',()=>{for(const value of [NaN,Infinity,-Infinity]){const a=demo();a.objects[0].position[0]=value;assert.throws(()=>validate(a));}});
test('invalid opening and shaft dimensions rejected',()=>{const a=demo();a.objects.find(o=>o.kind==='wall').opening.width=999;assert.throws(()=>validate(a));const b=demo();b.objects[0].hole.x=100;assert.throws(()=>validate(b));});
test('unsupported versions and giant scene rejected',()=>{const a=demo();a.schema='future/2';assert.throws(()=>validate(a));assert.throws(()=>validate(stressScene(2001)));});
test('load 500 objects: 6000 triangles with valid bounds',()=>{const s=validate(stressScene());assert.equal(s.objects.length,500);assert.equal(s.objects.reduce((n,o)=>n+mesh(o).triangles.length,0),6000);for(const o of s.objects){const b=bounds(mesh(o).triangles);assert.ok(b.max.every((v,i)=>v>b.min[i]));}});
test('new edits clear redo; history bounded at 100',()=>{const s=new Store();for(let i=0;i<110;i++){const n=clone(s.scene);n.name='Scene '+i;s.commit(n,'name');}assert.equal(s.undoStack.length,100);s.undo();const n=clone(s.scene);n.name='different';s.commit(n,'different');assert.equal(s.redoStack.length,0);});

test('100 deterministic XYZ rotations preserve opening/floor/wedge volumes',()=>{for(let i=0;i<100;i++){for(const obj of demo().objects.filter(o=>['floor','wall','ramp'].includes(o.kind))){const base=volume(mesh(obj).triangles);obj.rotation=[i*1.7-60,i*.8-32,i*2.3];obj.position=[i*.1-5,i*.17-8,i*.03];almost(volume(mesh(obj).triangles),base,1e-6);}}});

test('horizontal section is empty through the wall opening, not a fake line',()=>{const o=demo().objects.find(o=>o.kind==='wall');const seg=slice(mesh(o).triangles,o.position[2]+1);const left=o.position[0]+o.opening.offset-o.opening.width/2,right=left+o.opening.width;assert.ok(seg.length>0);for(const [a,b]of seg){const mid=(a[0]+b[0])/2;assert.ok(mid<=left+1e-7||mid>=right-1e-7);}});
