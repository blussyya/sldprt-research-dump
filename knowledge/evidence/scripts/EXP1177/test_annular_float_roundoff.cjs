'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,source,charts,starts]=process.argv.slice(2).map(x=>p.resolve(x));
const G=require(reader+'/src/geom/eval'),D=require(reader+'/src/display');
const tau=2*Math.PI,W=new Map(),C={};
const idx=q=>[q.file,q.stream,q.at].join(':');
const A=new Map(JSON.parse(fs.readFileSync(source)).rows.map(q=>[idx(q),q]));
const B=new Map(JSON.parse(fs.readFileSync(charts)).report.filter(q=>q.matches.length===1).map(q=>[idx(q),q.matches[0]]));
for(const r of JSON.parse(fs.readFileSync(starts)).out){
 const b=B.get(idx(r));
 if(!b||!A.has(idx(r)))continue;
 if(!W.has(r.file))W.set(r.file,[]);
 W.get(r.file).push({...r,source:A.get(idx(r)),chart:b.privateRingChart,witness:b});
}
const dv=new DataView(new ArrayBuffer(4));
const f32=x=>{dv.setFloat32(0,x,true);return dv.getUint32(0,true);};
const same=(a,b)=>a.length===b.length&&a.every((x,i)=>f32(x)===f32(b[i]));
const triple=(a)=>a.map(f32).join(':');
const wrap=(a,n)=>(a%n+n)%n;
function angles(k,n,mode,ringSense){
 const t=tau/n, index=wrap(k,n);
 let sign=1;
 const r=index/n;
 let a=tau*index/n;
 switch(mode){
  case 'step':a=index*t;break;
  case 'ratio':a=tau*r;break;
  case 'degrees':a=(index*(360/n))*(Math.PI/180);break;
  case 'degreesFirst':a=(index*360/n)*Math.PI/180;break;
  case 'signedStep':a=(index>n/2?index-n:index)*t;break;
  case 'iterated':a=0;for(let i=0;i<index;i++)a+=t;break;
  case 'iteratedNegative':a=0;for(let i=0;i<n-index;i++)a-=t;break;
  case 'upperSeam':a=index===0?tau:a;break;
  case 'forwardUpperSeam':a=index===0&&ringSense?tau:a;break;
  case 'backwardUpperSeam':a=index===0&&!ringSense?tau:a;break;
  case 'reverseStep':a=(n-index)*t;sign=-1;break;
  case 'reverseComplement':a=tau-a;sign=-1;break;
  case 'reverseInnerStep':if(!ringSense){a=(n-index)*t;sign=-1;}break;
  case 'reverseOuterStep':if(ringSense){a=(n-index)*t;sign=-1;}break;
  case 'reverseInnerComplement':if(!ringSense){a=tau-a;sign=-1;}break;
  case 'reverseOuterComplement':if(ringSense){a=tau-a;sign=-1;}break;
  case 'ratioUnwrapped':a=tau*k/n;break;
  case 'stepUnwrapped':a=t*k;break;
  case 'stepUpperUnwrapped':a=t*(k<0?k+n:k);break;
  case 'upperHalfFromPi':a=index>n/2?Math.PI+(index-n/2)*t:index*t;break;
  case 'lowerHalfFromPi':a=index<n/2?Math.PI-(n/2-index)*t:index*t;break;
  case 'quarterBlocks':{const q=Math.floor(index/(n/4)),j=index-q*n/4;a=q*Math.PI/2+j*t;break;}
  case 'reverseRecurrence':{
   let p=1,q=0;const u=Math.cos(t),v=Math.sin(t);
   for(let j=0;j<index;j++)[p,q]=[p*u-q*v,p*v+q*u];
   return [p,q];
  }
 }
 return [Math.cos(a),Math.sin(a)*sign];
}
function point(q,ring,k,n,basis,mode,style){
 const R=ring===0?q.chart.inner[0]:q.chart.outer[0];
 const x=G.unit(basis.endsWith('Plane')?q.chart.planeX:R.x);
 const y=G.cross(q.source.normal,x);
 const center=basis.startsWith('native')?R.center:q.source.center;
 const r=basis.startsWith('native')?R.radius:ring===0?q.source.inner:q.source.outer;
 const [a,b]=angles(k,n,mode,R.faceSense);
 if(style==='separate')return G.add(center,G.add(G.mul(x,a*r),G.mul(y,b*r)));
 return G.add(center,G.mul(G.add(G.mul(x,a),G.mul(y,b)),r));
}
function tris(vertices){
 const t=[];
 for(let i=2;i<vertices.length;i++){
  const indices=i%2===0?[i-2,i-1,i]:[i-1,i-2,i];
  t.push(indices.map(k=>vertices[k]));
 }
 return t;
}
function identity(t){
 const a=t.map(triple);return [a.join('|'),[a[1],a[2],a[0]].join('|'),[a[2],a[0],a[1]].join('|')].sort()[0];
}
function score(q,F,basis,mode,style,count,start){
 const V=Array.from({length:F.vertices.length/3},(_,i)=>Array.from(F.vertices.slice(3*i,3*i+3)));
 const actual=[];
 for(let j=0;j<F.triangleIndices.length;j+=3)
  actual.push(Array.from(F.triangleIndices.slice(j,j+3),i=>V[i]));
 const set=new Set(V.map(triple)),ringSet=new Set(),predicted=[];
 for(let j=0;j<count;j++)for(const k of [0,1])ringSet.add(triple(point(q,k,j,count,basis,mode,style)));
 for(let j=0;j<=count;j++)for(const k of [0,1])predicted.push(point(q,k,start+j,count,basis,mode,style));
 const T=tris(predicted),map=new Map();
 for(const t of T){
  const h=identity(t);map.set(h,(map.get(h)??0)+1);
 }
 let triangleHits=0,zeroTris=0,orientedSetHits=0;
 for(const [j,t]of actual.entries()){
  const h=identity(t),n=map.get(h)??0;
  if(n){orientedSetHits++;map.set(h,n-1);}
  if(!T[j])continue;
  if(t.every((v,i)=>same(T[j][i],v)))triangleHits++;
  if(t.every((v,i)=>T[j][i].every((x,k)=>Math.fround(x)===v[k])))zeroTris++;
 }
 return {vertices:[...set].filter(v=>ringSet.has(v)).length,uniqueSaved:set.size,
         exactUnorderedVertices:V.length===predicted.length&&set.size===ringSet.size&&[...ringSet].every(v=>set.has(v)),
         sameCount:V.length===predicted.length,triangleHits,zeroTris,orientedSetHits,
         fullUnordered:T.length===actual.length&&orientedSetHits===actual.length,
         full:T.length===actual.length&&triangleHits===actual.length,triangles:actual.length};
}
function exactTags(q,F){
 const result={};
 for(const basis of ['nativeRing','archiveRing','nativePlane','archivePlane']){
  const measuredAngle=q.startRadians[basis.endsWith('Plane')?'planeX':'innerX'];
  for(const mode of ['reduced','step','ratio','degrees','degreesFirst','signedStep','iterated','iteratedNegative','upperSeam','forwardUpperSeam','backwardUpperSeam','reverseStep','reverseComplement','reverseInnerStep','reverseOuterStep','reverseInnerComplement','reverseOuterComplement','ratioUnwrapped','stepUnwrapped','stepUpperUnwrapped','upperHalfFromPi','lowerHalfFromPi','quarterBlocks','reverseRecurrence'])
  for(const style of ['grouped','separate']){
   const tag=basis+'.'+mode+'.'+style;
   const n=q.n;const measuredStart=Math.round(measuredAngle*n/tau);
   for(const [key,count,phase]of [['measuredCountAndStart',n,measuredStart]])
    result[tag+'.'+key]=score(q,F,basis,mode,style,count,phase);
  }
 }
 return result;
}
const out=[];
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,rel)),h=createHash('sha256').update(raw).digest('hex').slice(0,8),Q=W.get(h);
 if(!Q)continue;
 W.delete(h);
 const S=D.parseSLDPRT(raw,z.inflateRawSync,z.inflateSync);
 for(const q of Q){
  const F=S.faces[q.displayIndex]; if(!F||F.stripLengths.length!==1)continue;
  const a=exactTags(q,F);
  for(const [k,r]of Object.entries(a)){
   const t=C[k]??={};
   for(const e of ['full','fullUnordered','sameCount','exactUnorderedVertices','orientedSetHits','triangleHits','zeroTris','triangles','vertices','uniqueSaved'])
    t[e]=(t[e]??0)+Number(r[e]);
  }
  out.push({file:h,code:q.code,stream:q.stream,owner:q.owner,slot:q.slot,at:q.at,face:q.face,n:q.n,displayIndex:q.displayIndex,checks:a});
 }
}
if(W.size)throw Error('missing fixture');
const ByCache=new Map();
for(const q of out)if(!ByCache.has(q.file+':'+q.displayIndex))ByCache.set(q.file+':'+q.displayIndex,q);
const deduplicated={};
for(const q of ByCache.values())for(const [name,a]of Object.entries(q.checks)){
 const c=deduplicated[name]??={};
 for(const [k,v]of Object.entries(a))c[k]=(c[k]??0)+Number(v);
}
const failures=[...ByCache.values()].filter(q=>!q.checks['nativeRing.reduced.grouped.measuredCountAndStart'].full);
console.log(JSON.stringify({counts:C,deduplicated,deduplicatedFaces:ByCache.size,
  failures:failures.map(q=>({file:q.file,code:q.code,index:q.displayIndex,n:q.n,checks:q.checks}))},null,1));
