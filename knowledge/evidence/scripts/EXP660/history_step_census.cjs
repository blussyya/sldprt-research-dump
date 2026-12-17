'use strict';
// Compare saved earlier states with analytical STEP trims in the same coordinates.
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,listing,stepRoot]=process.argv.slice(2).map(x=>path.resolve(x));
const xt=require(path.join(reader,'src/parasolid/xt.js'));
const {sections,streams}=require(path.join(reader,'src/parasolid/partition.js'));
const {topology}=require(path.join(reader,'src/parasolid/topology.js'));
const {build}=require(path.join(reader,'src/brep/native.js'));
const {readBrep}=require(path.join(reader,'src/step/read.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,U=1e-11;
const sub=(a,b)=>a.map((x,j)=>x-b[j]),dot=(a,b)=>a.reduce((n,x,j)=>n+x*b[j],0);
const near=(a,b)=>Math.hypot(...sub(a,b))<=T, parallel=(a,b)=>Math.abs(Math.abs(dot(a,b))-1)<=U;
const hash=x=>createHash('sha256').update(x).digest('hex');
const names=listing.endsWith('/-')?null:new Map(fs.readFileSync(listing,'utf8').trim().split('\n')
 .map(row=>row.split('\t')).map(x=>[x[3],x[1].replace(/\.sldprt$/i,'.step')]));
const add=(o,k,n=1)=>{o[k]=(o[k]??0)+n;};
const SURFACES=new Set(['plane','cylinder','sphere','cone','torus']);
function axisDistance(x,p,a){
 const d=sub(x,p), h=dot(d,a);
 return Math.hypot(...d.map((x,j)=>x-h*a[j]));
}
function surfaces(a,b){
 if(a.type!==b.type)return false;
 switch(a.type){
 case 'plane':return parallel(a.n,b.n)&&Math.abs(dot(sub(a.p,b.p),a.n))<=T;
 case 'cylinder':return parallel(a.a,b.a)&&axisDistance(a.p,b.p,b.a)<=T&&Math.abs(a.r-b.r)<=T;
 case 'sphere':return near(a.c,b.c)&&Math.abs(a.r-b.r)<=T;
 case 'torus':return parallel(a.a,b.a)&&near(a.c,b.c)&&Math.abs(a.r-b.r)<=T&&Math.abs(a.R-b.R)<=T;
 // Here cone placement and radius must be identical; no apex reconstruction is assumed.
 case 'cone':return dot(a.a,b.a)>=1-U&&near(a.p,b.p)&&Math.abs(a.r-b.r)<=T&&Math.abs(a.angle-b.angle)<=U;
 default:return false;
 }
}
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
function arc(c,v,sense){
 const u=v.map(p=>sub(p,c.c));
 if(u.some(x=>Math.abs(dot(x,c.n))>T||Math.abs(Math.hypot(...x)-c.r)>T))return null;
 const sorted=u.map(x=>x.map(y=>y/Math.hypot(...x)));
 const from=sorted[0],to=sorted[1];
 let d=Math.atan2(dot(c.n,cross(from,to)),dot(from,to));
 if(sense&&d<=0)d+=Math.PI*2;
 if(!sense&&d>=0)d-=Math.PI*2;
 const y=cross(c.n,from);
 return from.map((x,k)=>c.c[k]+c.r*(x*Math.cos(d/2)+y[k]*Math.sin(d/2)));
}
function edge(m,id){
 const e=m.edges.get(id);if(!e)return null;
 let c=e.curve;while(c.type==='trimmed')c=c.basis;
 const v=e.v?e.v.map(x=>m.vertices.get(x)?.p):[];
 if(v.some(x=>!x)||!['line','circle'].includes(c.type))return null;
 if(c.type==='circle'){
  if(v.length===0||v.length===2&&near(v[0],v[1]))return {c,v:null,mid:null,alt:null};
  if(v.length!==2)return null;
  const mid=arc(c,v,e.sameSense),alt=arc(c,v,!e.sameSense);
  if(!mid||!alt)return null;
  return {c,v,mid,alt};
 }
 return v.length===2?{c,v}:null;
}
const ends=(a,b)=>near(a[0],b[0])&&near(a[1],b[1])||near(a[0],b[1])&&near(a[1],b[0]);
const swap=process.env.FORCE_OTHER_ARC==='1';
function compareEdge(a,b){
 if(a.c.type!==b.c.type)return false;
 if(a.c.type==='line')return ends(a.v,b.v);
 if(!near(a.c.c,b.c.c)||!parallel(a.c.n,b.c.n)||Math.abs(a.c.r-b.c.r)>T)return false;
 if(!a.v||!b.v)return !a.v&&!b.v;
 return ends(a.v,b.v)&&near(swap?a.alt:a.mid,b.mid);
}
function inject(a,b,cmp){
 if(a.length!==b.length)return false;
 const used=new Set();
 function f(i){
  if(i===a.length)return true;
  for(let j=0;j<b.length;j++)if(!used.has(j)&&cmp(a[i],b[j])){
   used.add(j);
   if(f(i+1))return true;
   used.delete(j);
  }
  return false;
 }
 return f(0);
}
function compareLoop(a,b){
 if(a.length!==b.length||!a.length)return false;
 return a.some((_,offset)=>[1,-1].some(step=>a.every((x,j)=>compareEdge(x,b[(offset+step*j+a.length)%a.length]))));
}
function simplify(model){
 if(!model.faces.length||model.faces.length>20||model.bodies&&model.bodies.length!==1)return null;
 const faces=model.faces.map(f=>({surface:f.surface,loops:f.loops.map(l=>l.coedges.map(x=>edge(model,x.edge)))}));
 if(faces.some(f=>!SURFACES.has(f.surface.type)||!f.loops.length||f.loops.some(x=>!x.length||x.some(e=>!e))))return null;
 const key=faces.map(f=>f.surface.type+'-'+f.loops.map(l=>l.map(e=>e.c.type+(e.mid?'-arc':'')).sort().join('/')).sort().join(';')).sort().join('|');
 return {faces,key,partialArc:faces.some(f=>f.loops.some(l=>l.some(e=>e.mid)))};
}
function equal(a,b){
 if(!a||!b||a.key!==b.key)return false;
 return inject(a.faces,b.faces,(x,y)=>surfaces(x.surface,y.surface)&&inject(x.loops,y.loops,compareLoop));
}
const refs=new Map(), parts=[], seen=new Set(), total={}, codes={}, rows=[];
for(const dir of ['test files new','test files original','test files online']){
 const a=path.join(root,dir);
 for(const file of fs.readdirSync(a,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(file)||file.split(path.sep).includes('not-a-part'))continue;
  const filename=path.join(a,file), bytes=fs.readFileSync(filename), sig=hash(bytes),d=sig.slice(0,8);
  if(seen.has(sig))continue;seen.add(sig);
  const geo=path.join(maps,sig+'.json.gz');if(!fs.existsSync(geo))continue;
  const step=names?path.join(stepRoot,names.get(sig)??'-'):filename.replace(/[^/]+$/,'model.step');
  if(fs.existsSync(step)){
   const raw=fs.readFileSync(step,'utf8');
   let M;try{M=readBrep(raw);}catch{add(total,'unsupportedStep');}
   if(M){
    add(total,'readableStep');
    const o=simplify(M);
    if(o){
     const group=refs.get(o.key)??[];
     group.push([d,hash(raw).slice(0,12),o]);refs.set(o.key,group);
     add(total,'stepInScope');
    }else add(total,'stepOutsideTrimScope');
   }
  }
  parts.push([d,sig,filename]);
 }
}
for(const [d,sig,file] of parts){
 const bytes=fs.readFileSync(file), ix=JSON.parse(z.gunzipSync(fs.readFileSync(path.join(maps,sig+'.json.gz'))));
 const candidates=ix.streams.filter(s=>s.parts.some(p=>p.kind==='deltas'));
 if(!candidates.length)continue;
 const all=streams(bytes), group=codes[ix.version]??={};
 for(const s of candidates){
  const sec=sections(all[s.name],0).out;
  for(const [n,entry] of sec.entries()){
   if(entry.kind!=='deltas'||!sec[n-1])continue;
   const a=sec[n-1], base={bytes:Buffer.from(a.body),parsed:xt.parse(a.body,true)};
   if(base.parsed.error){add(total,'baseStopped');continue;}
   const snapshot=[];
   let rootShape;
   try{rootShape=simplify(build(base.parsed));}catch{}
   let baseRefs=[];
   if(rootShape)baseRefs=(refs.get(rootShape.key)??[]).filter(([, ,m])=>equal(rootShape,m));
   for(const q of [total,group]){
     add(q,'baseInScope',Number(Boolean(rootShape)));
     add(q,'basePartialArcs',Number(Boolean(rootShape?.partialArc)));
     add(q,'baseMatchesOwnSTEP',Number(baseRefs.some(x=>x[0]===d)));
     add(q,'baseWithPartialArcsMatchesOwnSTEP',Number(rootShape?.partialArc&&baseRefs.some(x=>x[0]===d)||0));
   }
   const out=delta(Buffer.from(entry.body),base,xt,(stage,live)=>{
    const t={...base.parsed,nodes:[...live.values()]};
    if(t.nodes.filter(n=>n.type===12).length!==1)return;
    let current;
    try{current=simplify(build(t));}catch{return;}
    if(!current)return;
    const possible=refs.get(current.key)??[];
    const hits=possible.filter(([, ,m])=>equal(current,m));
    snapshot.push({stage:stage.id,fork:Boolean(stage.header[4]),hit:hits.map(x=>x.slice(0,2)),
      outsideBase:hits.filter(x=>!baseRefs.some(y=>y[0]===x[0])).map(x=>x.slice(0,2)),
      bucket:possible.length,baseInScope:Boolean(rootShape),sourceDifferent:rootShape&&!equal(current,rootShape),
      faceN:current.faces.length,partialArc:current.partialArc});
   });
   if(out.error||Object.keys(out.mismatch??{}).length){add(total,'deltaStopped');continue;}
   const numeric=[];
   for(const x of snapshot){
    for(const q of [total,group]){
     add(q,'historyInScope');add(q,'stepsInEquivalentGroup',x.bucket);
     add(q,'historyMatchesSTEP',Number(x.hit.length>0));
     add(q,'partialArcMatchesSTEP',Number(x.partialArc&&x.hit.length>0));
     add(q,'historyMatchesOwnSTEP',Number(x.hit.some(y=>y[0]===d)));
     add(q,'historyMatchesOtherPartSTEP',Number(x.hit.some(y=>y[0]!==d)));
     add(q,'otherSTEPNotMatchedByBase',Number(x.baseInScope&&x.sourceDifferent&&x.outsideBase.some(y=>y[0]!==d)));
     add(q,'forkMatchesSTEP',Number(x.fork&&x.hit.length>0));
    }
    if(x.hit.length)numeric.push(x);
   }
   if(numeric.length)rows.push([d,s.id,ix.version,n,baseRefs.map(x=>x.slice(0,2)),numeric]);
  }
 }
}
const historicalMatches=new Set(rows.flatMap(r=>r[5].flatMap(q=>q.hit.map(p=>p[1]))));
const retainedReferences=[...refs.values()].flat().filter(r=>historicalMatches.has(r[1]));
const distinct=[];
for(const [d,sh,m] of retainedReferences){
 if(!distinct.some(x=>equal(m,x)))distinct.push(m);
}
total.distinctPartsWithHistoryMatches=new Set(rows.map(r=>r[0])).size;
total.stepGeometryGroupsWithHistoryMatches=distinct.length;
rows.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[3]-b[3]);
console.log(JSON.stringify({total,codes,rows},null,2));
