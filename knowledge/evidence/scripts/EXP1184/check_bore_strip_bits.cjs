'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,geometry,source,charts]=process.argv.slice(2).map(x=>p.resolve(x));
const D=require(reader+'/src/display'), G=require(reader+'/src/geom/eval');
const P=require(reader+'/src/parasolid/partition'), H=require(reader+'/src/container/history');
const U=require(reader+'/src/container/modern');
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
function railPoint(q,rail,k,n,basis,trig,mode) {
 const q0=wrap(k,n);
 const h=trig==='signed'&&q0>n/2?q0-n:q0;
 const cardinal=trig==='cardinal'&&4*q0%n===0;
 const theta=TAU*h/n;
 const [c,s]=cardinal?[[1,0],[0,1],[-1,0],[0,-1]][4*q0/n]:[Math.cos(theta),Math.sin(theta)];
 const U=q.c.x,V=G.cross(q.c.axis,U);
 let center=G.add(q.s.center,G.mul(q.s.normal,q.s.computed[rail])),r=q.s.radius;
 if(basis==='nativeRings'){center=q.c.loops[rail].centre;r=q.c.loops[rail].radius;}
 if(basis==='nativeAxis'){
  const t=G.dot(G.sub(center,q.c.offset),q.c.axis);
  center=G.add(q.c.offset,G.mul(q.c.axis,t));r=q.c.radius;
 }
 const offset=mode==='split'?G.add(G.mul(U,c*r),G.mul(V,s*r)):G.mul(G.add(G.mul(U,c),G.mul(V,s)),r);
 return G.add(center,offset).map(Math.fround);
}
function same(a,b){return a.every((v,j)=>Object.is(v,b[j]));}
function key(v){return v.map(x=>Object.is(x,-0)?'-0':String(x)).join(',');}
function triKey(t){
 const [a,b,c]=t.map(key);
 return [a+'|'+b+'|'+c,b+'|'+c+'|'+a,c+'|'+a+'|'+b].sort()[0];
}
function predictions(q,n,seed,basis,trig,mode){
 const V=[];
 for(let j=0;j<=n;j++){
  const k=seed.start+j*seed.direction;
  V.push(railPoint(q,seed.rail,k,n,basis,trig,mode),
         railPoint(q,1-seed.rail,k+seed.offset,n,basis,trig,mode));
 }
 const t=[];
 for(let i=2;i<V.length;i++){
  const u=i%2===0?[i-2,i-1,i]:[i-1,i-2,i];
  t.push(u.map(j=>V[j]));
 }
 return {V,t};
}
function compare(pred,actual,actualV,observedBag){
 const V=pred.V,t=pred.t,total=actual.length;
 let equal=0,unordered=0;
 for(const [i,q]of actual.entries())if(t[i]&&q.every((v,j)=>same(v,t[i][j])))equal++;
 const vertices=new Set(V.map(key)),saved=new Set(actualV.map(key));
 const sameVertexCount=V.length===actualV.length;
 let differentCoordinates=0,nearZeroDifferences=0,maxVertexComponentErrorMetres=0;
 if(sameVertexCount)for(const [i,q]of V.entries())for(const j of [0,1,2]){
  const b=actualV[i][j];
  if(Object.is(q[j],b))continue;
  differentCoordinates++;
  nearZeroDifferences+=Number(Math.max(Math.abs(b),Math.abs(q[j]))<1e-12);
  maxVertexComponentErrorMetres=Math.max(maxVertexComponentErrorMetres,Math.abs(q[j]-b));
 }
 const fullWithin1pm=actual.length===t.length&&actual.every((q,i)=>
  q.every((v,j)=>v.every((x,k)=>Math.abs(x-t[i][j][k])<=1e-12)));
 const B=new Map(observedBag);
 for(const q of t){
  const k=triKey(q),n=B.get(k)??0;
  if(n>0){unordered++;B.set(k,n-1);}
 }
 return {sameCount:t.length===total,exactVertexSet:vertices.size===saved.size&&[...vertices].every(x=>saved.has(x)),
         full:equal===total&&t.length===total,fullUnordered:unordered===total&&t.length===total,
         ordered:equal,unordered,total,fullWithin1pm,differentCoordinates,nearZeroDifferences,maxVertexComponentErrorMetres};
}
// The older display writer starts the lower rail one sector before the upper rail.
function versionSeed(writer,count){
 const offset=writer<8000?1:0;
 return {rail:0,start:offset?count-1:0,offset,direction:1};
}
function getBag(a){
 const m=new Map();
 for(const t of a){const k=triKey(t);m.set(k,(m.get(k)??0)+1);}
 return m;
}
function add(k,result){
 const x=sums[k]??={};
 for(const [name,v]of Object.entries(result))x[name]=name==='maxVertexComponentErrorMetres'?Math.max(x[name]??0,v):(x[name]??0)+Number(v);
}
for(const file of fs.readdirSync(root,{recursive:true}).sort()){
 if(!file.toLowerCase().endsWith('.sldprt'))continue;
 const raw=fs.readFileSync(p.join(root,file)),h=createHash('sha256').update(raw).digest('hex').slice(0,8),Q=W.get(h);
 if(!Q)continue;W.delete(h);
 const display=D.parseSLDPRT(raw,z.inflateRawSync,z.inflateSync);
 const streams=P.streams(raw), save=H.saved(Object.keys(streams),k=>streams[k]);
 const declaredWriter=U.displayListsVersion(streams);
 const savedMajor=save.version??save.history.at(-1)?.version??null;
 const writer=declaredWriter??(U.isOLE2(raw)?savedMajor:null);
 for(const q of Q){
  const f=display.faces[q.cache.displayIndex];
  const V=Array.from({length:f.vertices.length/3},(_,j)=>Array.from(f.vertices.slice(j*3,j*3+3)));
  const actual=[];
  for(let a=0;a<f.triangleIndices.length;a+=3)actual.push(Array.from(f.triangleIndices.slice(a,a+3),j=>V[j]));
  const bag=getBag(actual),n=q.cache.known[0].sectors;
  const measured=readSeed(q,V,n);
  if(!measured)continue;
  const result={};
  for(const [which,code] of [['writerVersion',writer],['lastSaveVersion',savedMajor]]){
   if(!code)continue;
   for(const [kind,count] of [['source24',24],['measuredCount',n]]){
    const seed=versionSeed(code,count);
    const tag=[which,kind].join(':');
    const checked=compare(predictions(q,count,seed,'sourceCenter','reduced','split'),actual,V,bag);
    result[tag]=checked;add(tag,checked);
   }
  }
  for(const [which,count]of [['source24',24],['measuredCount',n]]){
   for(const rail of ['stockEntry','stockExit','nativeFirst']){
    const k=rail==='stockEntry'?1:rail==='stockExit'?0:q.c.firstRail;
    const direction=(k===0?1:-1)*(G.dot(q.s.normal,q.c.axis)>=0?1:-1);
    for(const phase of ['nativeAxis','firstRingAxis','lowRingAxis']){
     const a=phase==='nativeAxis'?0:angle(q.c,q.c.loops[phase==='firstRingAxis'?q.c.firstRail:0].x);
     const start=Math.round(a*count/TAU);
     for(const offset of [0,-1,1]){
      const seed={rail:k,start,direction,offset};
      for(const basis of ['sourceCenter','nativeRings','nativeAxis'])
      for(const trig of ['reduced','signed','cardinal'])
      for(const mode of ['split','group']){
       const tag=[which,rail,phase,offset,basis,trig,mode].join(':');
       const z=compare(predictions(q,count,seed,basis,trig,mode),actual,V,bag);
       result[tag]=z;add(tag,z);
      }
     }
    }
   }
  }
  for(const basis of ['sourceCenter','nativeRings','nativeAxis'])
  for(const trig of ['reduced','signed','cardinal'])
  for(const mode of ['split','group']){
   const tag=['measuredSeed',basis,trig,mode].join(':');
   const z=compare(predictions(q,n,measured,basis,trig,mode),actual,V,bag);
   result[tag]=z;add(tag,z);
  }
  out.push({h,i:q.s.i,code:q.s.c,at:q.s.at,face:q.s.face,role:q.s.role,displayIndex:q.cache.displayIndex,
            n,later:q.s.later,firstNativeRail:q.c.firstRail,savedMajor,declaredWriter,writer,measured,
            result:Object.fromEntries(Object.entries(result).filter(([k])=>
              k.startsWith('measuredSeed:')||k.startsWith('writerVersion:')||k.startsWith('lastSaveVersion:')||
              k.endsWith(':stockExit:nativeAxis:0:sourceCenter:reduced:split')))});
 }
}
if(W.size)throw Error('missing fixture');
console.log(JSON.stringify({counts:{uniqueCacheFaces:keys.size,compared:out.length},sums,rows:out},null,1));
