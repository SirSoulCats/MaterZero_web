// Column-major matrices. World convention: X/Y plan, Z up; metres.
export const add=(a,b)=>a.map((v,i)=>v+b[i]);
export const sub=(a,b)=>a.map((v,i)=>v-b[i]);
export const mul=(a,s)=>a.map(v=>v*s);
export const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
export const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
export const length=a=>Math.hypot(...a);
export const norm=a=>mul(a,1/(length(a)||1));
export const rad=d=>d*Math.PI/180;
export function rotate(p,r){let [x,y,z]=p;let a=rad(r[0]),b=rad(r[1]),c=rad(r[2]);[y,z]=[y*Math.cos(a)-z*Math.sin(a),y*Math.sin(a)+z*Math.cos(a)];[x,z]=[x*Math.cos(b)+z*Math.sin(b),-x*Math.sin(b)+z*Math.cos(b)];return [x*Math.cos(c)-y*Math.sin(c),x*Math.sin(c)+y*Math.cos(c),z];}
export const world=(p,o)=>add(rotate(p,o.rotation),o.position);
export function mm(a,b){const o=new Float32Array(16);for(let c=0;c<4;c++)for(let r=0;r<4;r++)for(let k=0;k<4;k++)o[c*4+r]+=a[k*4+r]*b[c*4+k];return o;}
export function mv(m,p){const v=[...p,1];return [0,1,2,3].map(r=>v.reduce((s,x,c)=>s+m[c*4+r]*x,0));}
export function perspective(fov,aspect,near,far){const f=1/Math.tan(fov/2),nf=1/(near-far);return new Float32Array([f/aspect,0,0,0,0,f,0,0,0,0,(far+near)*nf,-1,0,0,2*far*near*nf,0]);}
export function lookAt(eye,target){const z=norm(sub(eye,target)),x=norm(cross([0,0,1],z)),y=cross(z,x);return new Float32Array([x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,-dot(x,eye),-dot(y,eye),-dot(z,eye),1]);}
export function project(p,m,w,h){const q=mv(m,p);return {x:(q[0]/q[3]*.5+.5)*w,y:(.5-q[1]/q[3]*.5)*h,depth:q[2]/q[3],front:q[3]>0};}
export function rayTriangle(origin,dir,a,b,c){const e1=sub(b,a),e2=sub(c,a),p=cross(dir,e2),det=dot(e1,p);if(Math.abs(det)<1e-9)return null;const inv=1/det,t=sub(origin,a),u=dot(t,p)*inv;if(u<0||u>1)return null;const q=cross(t,e1),v=dot(dir,q)*inv;if(v<0||u+v>1)return null;const dist=dot(e2,q)*inv;return dist>1e-6?dist:null;}
