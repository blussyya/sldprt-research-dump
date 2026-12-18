'use strict';

// EXP-874. Check cached ellipse trims against native faces in the same configuration.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,maps,filter='']=process.argv.slice(2);
const P=require(p.join(p.resolve(reader),'src/parasolid/partition')),X=require(p.join(p.resolve(reader),'src/parasolid/xt'));
const {build}=require(p.join(p.resolve(reader),'src/brep/native')),{topology}=require(p.join(p.resolve(reader),'src/parasolid/topology'));
const G=require(p.join(p.resolve(reader),'src/geom/eval')),{edgePath}=require(p.join(p.resolve(reader),'src/brep/volume'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
// Evaluate only cached plane faces whose boundary contains an ellipse.
const GUID=Buffer.from('231dd571da8148a2a85898b21b89ef99','hex'),T=1e-9;
const {sub,dot,add,mul,dist}=G,counts={},bySave={},report=[],byPart=[];
const addCount=(k,n=1)=>{counts[k]=(counts[k]??0)+n;};
function loop(M,L){
 const rows=[];
 for(const co of L.coedges){
  const e=M.edges.get(co.edge);if(!e||!['line','circle','ellipse'].includes(e.curve.type))return null;
  const c=e.curve,n=e.v?e.v.map(v=>M.vertices.get(v)?.p):null;
  if(n&&n.some(p=>!p))return null;
  const x={type:c.type,xyz:n,r:c.r,centre:c.c,normal:c.n,axis:c.x,r1:c.r1,r2:c.r2,id:e.id};
  if(n&&['circle','ellipse'].includes(x.type)){
   const v=edgePath(e,M.vertices);
   if(!Number.isFinite(v.t0)||!Number.isFinite(v.t1))return null;
   x.mid=G.curvePoint(v.c,(v.t0+v.t1)/2);
   x.q1=G.curvePoint(v.c,v.t0+(v.t1-v.t0)/4);
   x.q3=G.curvePoint(v.c,v.t0+3*(v.t1-v.t0)/4);
   x.span=Math.abs(v.t1-v.t0);
   if(!x.mid||!x.mid.every(Number.isFinite))return null;
  }
  rows.push(x);
 }
 return rows;
}
function face(M,f){
 if(f.surface.type!=='plane'||!f.loops.length)return null;
 const loops=f.loops.map(q=>loop(M,q));
 if(loops.some(q=>!q||!q.length))return null;
 const ftypes=JSON.stringify(loops.map(row=>row.map(e=>e.type+(e.xyz?' open':' closed')).sort().join(',')).sort());
 return {loops,ftypes,plane:f.surface,id:f.id,body:f.body};
}
function eq(a,b,delta){
 if(a.type!==b.type||!!a.xyz!==!!b.xyz)return false;
 if(a.type==='ellipse'){
  if(Math.abs(a.r1-b.r1)>T||Math.abs(a.r2-b.r2)>T||dist(add(a.centre,delta),b.centre)>T) return false;
  if(Math.abs(Math.abs(dot(a.normal,b.normal))-1)>1e-12||Math.abs(Math.abs(dot(a.axis,b.axis))-1)>1e-12)return false;
  if(a.mid&&(dist(add(a.mid,delta),b.mid)>T||Math.abs(a.span-b.span)>1e-12))return false;
  if(a.q1){const E=[a.q1,a.q3].map(q=>add(q,delta));
   if(!((dist(E[0],b.q1)<=T&&dist(E[1],b.q3)<=T)||(dist(E[0],b.q3)<=T&&dist(E[1],b.q1)<=T))) return false;
  }
 }
 if(a.type==='circle'){
  if(Math.abs(a.r-b.r)>T||dist(add(a.centre,delta),b.centre)>T||Math.abs(Math.abs(dot(a.normal,b.normal))-1)>1e-12)return false;
  if(a.mid&&dist(add(a.mid,delta),b.mid)>T)return false;
 }
 if(!a.xyz)return true;
 const e=a.xyz.map(x=>add(x,delta));
 return (dist(e[0],b.xyz[0])<=T&&dist(e[1],b.xyz[1])<=T)||(dist(e[0],b.xyz[1])<=T&&dist(e[1],b.xyz[0])<=T);
}
function rings(a,b,delta){
 if(a.length!==b.length)return false;
 const n=a.length;
 for(const sign of [1,-1])for(let j=0;j<n;j++){
  if(a.every((x,i)=>eq(x,b[(j+n+i*sign)%n],delta)))return true;
 }
 return false;
}
function match(a,b,h0,extra){
 if(a.ftypes!==b.ftypes||Math.abs(Math.abs(dot(a.plane.n,b.plane.n))-1)>1e-12)return false;
 const ax=mul(a.plane.n,h0),dv=extra?add(ax,extra):ax;
 const free=new Set(b.loops.keys());
 for(const L of a.loops){
  const k=[...free].find(i=>rings(L,b.loops[i],dv));
  if(k===undefined)return false;
  free.delete(k);
 }
 return true;
}
function roles(x){
 const N=new Map(x.nodes.map(n=>[n.index,n])),r=new Map();
 for(const o of x.nodes){
  if(o.type!==81)continue;
  const k=N.get(N.get(o.values.definition)?.values?.identifier)?.values?.string;
  if(k!=='LAST_BODY_MODIFYING_FEATURE_ID')continue;
  const a=o.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  if(a.length===1)r.set(o.values.owner,a[0]);
 }
 return r;
}
function readState(XT,id,cache){
 if(topology(XT).errors.length){addCount('badNativeStates');return;}
 let M;try{M=build(XT);}catch{addCount('badNativeBuild');return;}
 addCount('nativeStates');const types=new Set(cache.map(q=>q.face.ftypes));
 const R=roles(XT),F=M.faces.filter(f=>f.surface.type==='plane').map(f=>{try{return face(M,f);}catch{return null;}}).filter(f=>f&&types.has(f.ftypes));
 for(const c of cache){
  for(const f of F){
   const shift=dot(sub(f.plane.p,c.face.plane.p),c.face.plane.n);
   if(!match(c.face,f,shift))continue;
   if(Math.abs(shift)<=T)c.direct.push([id,f.id,f.body,R.get(f.body)??null]);
   else c.shift.push([id,f.id,f.body,R.get(f.body)??null,shift]);
   if(match(c.face,f,shift,mul(c.face.plane.x,1e-6)))c.shiftedControl++;
   if(!c.badRadius){
    let edited=false;
    const L=c.face.loops.map(row=>row.map(edge=>{
     if(edited||edge.type!=='ellipse')return edge;
     edited=true;return {...edge,r1:edge.r1+1e-6};
    }));
    if(!edited)throw Error('ellipse filter admitted a nonellipse');
    c.badRadius={...c.face,loops:L};
   }
   addCount('expandedRadiusControlChecked');
   if(match(c.badRadius,f,shift))addCount('expandedRadiusControlMatched');
  }
 }
}

function alternateStream(raw,map,id){
 const out=[];
 for(const [a,b,t,...v] of map.spans){
  if(v[0]!==id)continue;
  if(t==='deflate')out.push([0,z.inflateRawSync(raw.subarray(a,b))]);
  else if(t==='stream'||t==='miniStream')out.push([v[1],raw.subarray(a,b)]);
 }
 return Buffer.concat(out.sort((x,y)=>x[0]-y[0]).map(a=>a[1]));
}

for(const f of ['test files original','test files new','test files online']){
 const dir=p.join(root,f);
 if(!fs.existsSync(dir))continue;
 for(const k of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(k)||k.includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(dir,k)),h=createHash('sha256').update(bytes).digest('hex');
  if(filter&&!h.startsWith(filter))continue;
  const im=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
  if(im.sha!==h)throw Error('fixture hash changed');
  const version=im.version,V=bySave[version]??(bySave[version]={parts:0,cache:0,directCurrent:0,directHistoryOnly:0,shiftOnly:0,notMatched:0});
  V.parts++;
  let streams;try{streams=P.streams(bytes);}catch{addCount('badContainer');continue;}
  addCount('parts');
  for(const [name,raw] of Object.entries(streams)){
   if(!/Config-\d+-ResolvedFeatures$/.test(name))continue;
   const b=Buffer.from(raw);addCount('RFstreams');const cache=[];
   const region=im.streams.find(s=>s.name===name);
   if(!region||!b.equals(alternateStream(bytes,im,region.id)))throw Error('alternate extraction disagreed: '+h);

   for(let at=b.indexOf(GUID);at>=0;at=b.indexOf(GUID,at+1)){
    addCount('cachedEnvelopes');
    if(at<4)continue;
    const s=P.sections(b,at-4).out[0];if(!s||s.kind!=='plain'){addCount('cachedOther');continue;}
    const x=X.parse(s.body,true);if(x.error||topology(x).errors.length){addCount('badCachedTopology');continue;}
    let M;try{M=build(x);}catch{addCount('badCachedBuild');continue;}
    if(M.faces.length!==1){addCount('notOneFace');continue;}
    if(M.faces[0].surface.type!=='plane'){addCount('notPlane');continue;}
    let F;try{F=face(M,M.faces[0]);}catch{F=null;}
    if(!F){addCount('unsupportedCurve');continue;}
    if(!F.loops.some(q=>q.some(e=>e.type==='ellipse'))){addCount('analyticWithoutEllipse');continue;}
    addCount('testedCache');
    cache.push({start:at-4,face:F,direct:[],shift:[],shiftedControl:0});
   }
   if(!cache.length)continue;
   const a=streams[name.replace(/-ResolvedFeatures$/,'-Partition')];
   if(!a){addCount('missingNativeScope',cache.length);continue;}
   const R=P.sections(a,0).out;
   for(const [j,s] of R.entries()){
    if(s.kind!=='partition')continue;
    const bytes=Buffer.from(s.body),q=X.parse(bytes,true);
    if(q.error){addCount('badNativeParse');continue;}
    readState(q,'final:'+j,cache);
    if(R[j+1]?.kind!=='deltas')continue;
    const res=delta(Buffer.from(R[j+1].body),{bytes,parsed:q},X,(g,live)=>readState({...q,nodes:[...live.values()]},g.id,cache));
    if(res.error||Object.keys(res.mismatch??{}).length)addCount('failedHistoryScopes');
   }
   for(const c of cache){
    addCount(c.direct.length?'directCache':c.shift.length?'shiftOnlyCache':'notMatchedCache');
    const mode=c.direct.some(x=>typeof x[0]==='string')?'directCurrent':c.direct.length?'directHistoryOnly':c.shift.length?'shiftOnly':'notMatched';
    V[mode]++; V.cache++; addCount(mode); byPart.push([h,version,c.start,mode]);
    addCount('shiftedControlMatches',c.shiftedControl);
    addCount('matchingNativeFaces',c.direct.length+c.shift.length);
    if(!c.direct.length&&!c.shift.length)continue;
    report.push([h,version,name,c.start,c.face.loops.length,c.face.loops.reduce((n,L)=>n+L.length,0),c.direct,c.shift]);
   }
  }
 }
}
console.log(JSON.stringify({counts,bySave,report,byPart},null,1));
