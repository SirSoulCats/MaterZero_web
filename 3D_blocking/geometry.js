import {triangulate,localOutline,inset} from './polygon.js';
import {world,sub,cross,norm,dot,add,mul} from './math.js';
export const KINDS={box:'Объём',platform:'Площадка',wall:'Стена с проёмом',floor:'Перекрытие с шахтой',ramp:'Наклонная поверхность',slab:'Плита',cylinder:'Цилиндр',sphere:'Сфера',room:'Комната',prism:'Контурный объём',marker:'Маркер'};
const EPS=1e-7;
function prism(x0,x1,y0,y1,z0,z1){if(x1-x0<EPS||y1-y0<EPS||z1-z0<EPS)return [];const p=[[x0,y0,z0],[x1,y0,z0],[x1,y1,z0],[x0,y1,z0],[x0,y0,z1],[x1,y0,z1],[x1,y1,z1],[x0,y1,z1]];return [[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]].map(f=>f.map(i=>p[i]));}
export function localFaces(o){const [w,d,h]=o.size,x=-w/2,X=w/2,y=-d/2,Y=d/2;let faces=[];
 if(o.kind==='room'||o.kind==='prism'){const p=localOutline(o),top=o.kind==='room'?o.floorThickness:h;faces.push(...extrude(p,0,top));if(o.kind==='room'){const inner=inset(p,o.wallThickness);for(let i=0;i<p.length;i++){const j=(i+1)%p.length,a=p[i],b=p[j],c=inner[j],d=inner[i];faces.push(...extrude([a,b,c,d],top,h));}}}
 else if(o.kind==='cylinder'){const n=24,ring=Array.from({length:n},(_,i)=>[Math.cos(i*2*Math.PI/n)*w/2,Math.sin(i*2*Math.PI/n)*d/2]);faces.push(...extrude(ring,0,h));}
 else if(o.kind==='sphere'){const n=24,k=12,point=(i,j)=>{const a=-Math.PI/2+i*Math.PI/k,b=j*2*Math.PI/n;return [Math.cos(a)*Math.cos(b)*w/2,Math.cos(a)*Math.sin(b)*d/2,(Math.sin(a)+1)*h/2];};for(let i=0;i<k;i++)for(let j=0;j<n;j++){if(i===0)faces.push([point(i,j),point(i+1,j+1),point(i+1,j)]);else if(i===k-1)faces.push([point(i,j),point(i,j+1),point(i+1,j)]);else faces.push([point(i,j),point(i,j+1),point(i+1,j+1),point(i+1,j)]);}}
 else if(o.kind==='marker'){const p=[[0,0,h],[w/2,0,h*.35],[0,d/2,h*.35],[-w/2,0,h*.35],[0,-d/2,h*.35],[0,0,0]];for(let i=1;i<=4;i++){const j=i===4?1:i+1;faces.push([p[0],p[i],p[j]],[p[5],p[j],p[i]]);}}
 else if(o.kind==='wall'){const {width:ow,height:oh,sill,offset}=o.opening;const l=offset-ow/2,r=offset+ow/2;faces.push(...prism(x,l,y,Y,0,h),...prism(r,X,y,Y,0,h),...prism(l,r,y,Y,0,sill),...prism(l,r,y,Y,sill+oh,h));}
 else if(o.kind==='floor'){const {width:hw,depth:hd,x:ox,y:oy}=o.hole;const l=ox-hw/2,r=ox+hw/2,b=oy-hd/2,t=oy+hd/2;faces.push(...prism(x,l,y,Y,0,h),...prism(r,X,y,Y,0,h),...prism(l,r,y,b,0,h),...prism(l,r,t,Y,0,h));}
 else if(o.kind==='ramp'){const thin=Math.min(.18,h*.5),p=[[x,y,0],[X,y,0],[X,Y,0],[x,Y,0],[x,y,thin],[X,y,h],[X,Y,h],[x,Y,thin]];faces=[[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]].map(f=>f.map(i=>p[i]));}
 else faces=prism(x,X,y,Y,0,h);return faces;}
export function mesh(o){const faces=localFaces(o).map(f=>f.map(p=>world(p,o))),triangles=[];for(const f of faces)for(let i=1;i<f.length-1;i++)triangles.push([f[0],f[i],f[i+1]]);return {faces,triangles};}
export function slice(triangles,z){const segments=[];for(const tri of triangles){const hits=[];for(let i=0;i<3;i++){const a=tri[i],b=tri[(i+1)%3],da=a[2]-z,db=b[2]-z;if(Math.abs(da)<EPS&&Math.abs(db)<EPS){segments.push([a,b]);continue;}if((da<-EPS&&db>EPS)||(da>EPS&&db<-EPS)||Math.abs(da)<EPS){const t=Math.abs(da)<EPS?0:da/(da-db);const p=add(a,mul(sub(b,a),t));if(!hits.some(q=>Math.hypot(q[0]-p[0],q[1]-p[1])<EPS))hits.push(p);}}if(hits.length===2)segments.push(hits);}return segments;}
export function bounds(triangles){const p=triangles.flat();return {min:[0,1,2].map(i=>Math.min(...p.map(v=>v[i]))),max:[0,1,2].map(i=>Math.max(...p.map(v=>v[i])))};}
export function normal(tri){return norm(cross(sub(tri[1],tri[0]),sub(tri[2],tri[0])));}
export function volume(triangles){return Math.abs(triangles.reduce((s,[a,b,c])=>s+dot(a,cross(b,c))/6,0));}

function extrude(points,z0,z1){const faces=[];for(const tri of triangulate(points)){faces.push([...tri].reverse().map(p=>[...p,z0]),tri.map(p=>[...p,z1]));}for(let i=0;i<points.length;i++){const a=points[i],b=points[(i+1)%points.length];faces.push([[...a,z0],[...b,z0],[...b,z1],[...a,z1]]);}return faces;}
