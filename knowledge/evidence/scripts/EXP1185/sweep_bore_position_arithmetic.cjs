'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,geometry,source,charts]=process.argv.slice(2).map(x=>p.resolve(x));
const D=require(reader+'/src/display'), G=require(reader+'/src/geom/eval');
const TAU=2*Math.PI, W=new Map(),keys=new Set(),out=[],sums={};
const wrap=(k,n)=>((k%n)+n)%n;
const qkey=q=>[q.h,q.i,q.at,q.face,q.role,q.later,q.earlier].join(':');
const sourceRows=new Map(JSON.parse(fs.readFileSync(source)).map(q=>[qkey(q),q]));
const info=new Map(JSON.parse(fs.readFileSync(charts)).rows.map(q=>[qkey(q),q.rings.chart]));
for(const q of JSON.parse(fs.readFileSync(geometry)).rows){
 if(q.matches.length!==1)continue;
 const f=q.matches[0],k=q.h+':'+f.displayIndex;
 if(keys.has(k))continue;
 keys.add(k);
 const s=sourceRows.get(qkey(q)),c=info.get(qkey(q));
 if(!s||!c)throw Error('source chart missing');
 if(!W.has(q.h))W.set(q.h,[]);
 W.get(q.h).push({s,c,cache:f});
}
function angle(chart,q){
 const x=G.dot(q,chart.x),y=G.dot(q,G.cross(chart.axis,chart.x));
 return Math.atan2(y,x);
}
function tip(q,x,n) {
 const d=G.sub(x,q.s.center),t=G.dot(d,q.s.normal);
 const rail=Math.abs(t-q.s.computed[0])<=Math.abs(t-q.s.computed[1])?0:1;
 const th=angle(q.c,d),k=Math.round(th*n/TAU);
 return {rail,k:wrap(k,n),phaseError:Math.abs(th-k*TAU/n)};
}
function readSeed(q,verts,n){
 const [first,second,third]=verts.slice(0,3).map(v=>tip(q,v,n));
 const diff=wrap(third.k-first.k,n);
 if(first.rail===second.rail||third.rail!==first.rail|| (diff!==1&&diff!==n-1))return null;
 return {rail:first.rail,start:first.k,offset:wrap(second.k-first.k,n),direction:diff===1?1:-1,
         maxPhaseError:Math.max(first.phaseError,second.phaseError,third.phaseError)};
}
function anglePair(k,n,m){
 const j=wrap(k,n),s=j>n/2?j-n:j;
 if(m==='cardinal'&&4*j%n===0)return [[1,0],[0,1],[-1,0],[0,-1]][4*j/n];
 if(m==='reducedQuarter'){
   const q=Math.round(4*j/n),t=(j-q*n/4)*TAU/n,c=Math.cos(t),s0=Math.sin(t);
   return [[c,s0],[-s0,c],[-c,-s0],[s0,-c]][wrap(q,4)];
 }
 if(m==='recurrence'){
   const C=Math.cos(TAU/n),S=Math.sin(TAU/n);
   let x=1,y=0;
   for(let i=0;i<j;i++)[x,y]=[x*C-y*S,x*S+y*C];
   return [x,y];
 }
 const u=m==='signed'?TAU*s/n:m==='unwrapped'?TAU*k/n:
         m==='step'?j*(TAU/n):m==='degrees'?(360*j/n)*(Math.PI/180):
         m==='floatAngle'?Math.fround(TAU*j/n):TAU*j/n;
 if(m==='sinCos')return [Math.sin(u+Math.PI/2),Math.sin(u)];
 if(m==='cosSin')return [Math.cos(u),Math.cos(u-Math.PI/2)];
 if(m==='floatTrig')return [Math.fround(Math.cos(u)),Math.fround(Math.sin(u))];
 return [Math.cos(u),Math.sin(u)];
}
function railPoint(q,rail,k,n,basis,trig,mode,scale){
 const U=q.c.x,V=G.cross(q.c.axis,U);
 let center=G.add(q.s.center,G.mul(q.s.normal,q.s.computed[rail])),r=q.s.radius;
 if(basis==='nativeRings'){center=q.c.loops[rail].centre;r=q.c.loops[rail].radius;}
 if(basis==='nativeAxis'){
  const t=G.dot(G.sub(center,q.c.offset),q.c.axis);
  center=G.add(q.c.offset,G.mul(q.c.axis,t));r=q.c.radius;
 }
 const [a,b]=anglePair(k,n,trig),rr=r*scale;
 return center.map((v,j)=>{
  const c=v*scale,x=U[j],y=V[j],u=x*(a*rr),w=y*(b*rr);
  const result=mode==='split'?c+(u+w):mode==='group'?c+(x*a+y*b)*rr:
               mode==='left'?(c+u)+w:mode==='right'?(c+w)+u:
               mode==='lateScale'?c+(x*a)*rr+(y*b)*rr:Math.fround(c)+Math.fround(u+w);
  return Math.fround(result/scale);
 });
}
function predictions(q,n,seed,basis,trig,mode,scale){
 const V=[];
 for(let j=0;j<=n;j++){
  const k=seed.start+j*seed.direction;
  V.push(railPoint(q,seed.rail,k,n,basis,trig,mode,scale),
         railPoint(q,1-seed.rail,k+seed.offset,n,basis,trig,mode,scale));
 }
 const t=[];
 for(let i=2;i<V.length;i++){
  const ids=i%2===0?[i-2,i-1,i]:[i-1,i-2,i];
  t.push(ids.map(j=>V[j]));
 }
 return {V,t};
}
function same(a,b){return a.every((v,j)=>Object.is(v,b[j]));}
function key(v){return v.map(x=>Object.is(x,-0)?'-0':String(x)).join(',');}
function triKey(t){
 const [a,b,c]=t.map(key);
 return [a+'|'+b+'|'+c,b+'|'+c+'|'+a,c+'|'+a+'|'+b].sort()[0];
}
function compare(pred,actual,actualV,observedBag){
 const V=pred.V,t=pred.t,total=actual.length;
 let equal=0,unordered=0;
 for(const [i,q]of actual.entries())if(t[i]&&q.every((v,j)=>same(v,t[i][j])))equal++;
 const vertices=new Set(V.map(key)),saved=new Set(actualV.map(key));
 const B=new Map(observedBag);
 for(const q of t){
  const k=triKey(q),n=B.get(k)??0;
  if(n>0){unordered++;B.set(k,n-1);}
 }
 return {sameCount:t.length===total,exactVertexSet:vertices.size===saved.size&&[...vertices].every(x=>saved.has(x)),
         full:equal===total&&t.length===total,fullUnordered:unordered===total&&t.length===total,
         ordered:equal,unordered,total};
}
function getBag(a){
 const m=new Map();
 for(const t of a){const k=triKey(t);m.set(k,(m.get(k)??0)+1);}
 return m;
}
function add(k,result){
 const x=sums[k]??={};
 for(const [name,v]of Object.entries(result))x[name]=(x[name]??0)+Number(v);
}
for(const file of fs.readdirSync(root,{recursive:true}).sort()){
 if(!file.toLowerCase().endsWith('.sldprt'))continue;
 const raw=fs.readFileSync(p.join(root,file)),h=createHash('sha256').update(raw).digest('hex').slice(0,8),Q=W.get(h);
 if(!Q)continue;W.delete(h);
 const display=D.parseSLDPRT(raw,z.inflateRawSync,z.inflateSync);
 for(const q of Q){
  const f=display.faces[q.cache.displayIndex];
  const V=Array.from({length:f.vertices.length/3},(_,j)=>Array.from(f.vertices.slice(j*3,j*3+3)));
  const actual=[];
  for(let a=0;a<f.triangleIndices.length;a+=3)actual.push(Array.from(f.triangleIndices.slice(a,a+3),j=>V[j]));
  const bag=getBag(actual),n=q.cache.known[0].sectors;
  const measured=readSeed(q,V,n);
  if(!measured)continue;
  const result={};
  for(const basis of ['sourceCenter','nativeRings','nativeAxis'])
  for(const trig of ['reduced','signed','cardinal','step','degrees','unwrapped','sinCos','cosSin','floatAngle','floatTrig','recurrence','reducedQuarter'])
  for(const mode of ['split','group','left','right','lateScale','f32Add'])
  for(const scale of [1,1000,.001]){
   const tag=[basis,trig,mode,scale].join(':');
   const z=compare(predictions(q,n,measured,basis,trig,mode,scale),actual,V,bag);
   result[tag]=z;add(tag,z);
  }
  out.push({h,i:q.s.i,code:q.s.c,at:q.s.at,face:q.s.face,role:q.s.role,displayIndex:q.cache.displayIndex,
            n,later:q.s.later,firstNativeRail:q.c.firstRail,measured,result});
 }
}
if(W.size)throw Error('missing fixture');
const baseline='sourceCenter:reduced:split:1';
const ranked=Object.keys(sums).sort((a,b)=>sums[b].full-sums[a].full||sums[b].ordered-sums[a].ordered);
const selected=new Set([baseline,ranked[0],'nativeRings:reduced:split:1']);
const reduced=out.map(q=>({...q,fullInAnyTest:Object.values(q.result).some(v=>v.full),
  result:Object.fromEntries(Object.entries(q.result).filter(([k])=>selected.has(k)))}));
console.log(JSON.stringify({counts:{uniqueCacheFaces:keys.size,compared:out.length},
                            sums,bestGlobal:ranked[0],rows:reduced},null,1));
