'use strict';

// EXP-428. Join the off-surface chord positions to the adjacent face.
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),crypto=require('node:crypto');
const rd=x=>JSON.parse(zlib.gunzipSync(fs.readFileSync(x)));
const [root,maps,reader,refs,foot,out]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(path.join(reader,'src/parasolid/partition'));
const {build}=require(path.join(reader,'src/brep/native'));
const {extractDisplayLists}=require(path.join(reader,'src/display'));
const {surfaceEval}=require(path.join(reader,'src/geom/eval'));
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const refsMap=new Map(rd(refs).filter(r=>r[6][8].length).map(r=>[[r[0],r[1],r[2],r[4]].join(':'),r[6][8]]));
const faceMap=new Map(rd(foot).filter(r=>r[9]&&r[7]===r[8]).map(r=>[[r[0],r[1],r[2],r[4]].join(':'),r[8]]));
const files=new Set([...faceMap.keys()].map(x=>x.split(':')[0]));
const result=[],seen=new Set();
for(const dir of ['test files new','test files original','test files online'])for(const file of fs.readdirSync(path.join(root,dir),{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file)||file.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(root,dir,file)),d=sha(raw);
 if(!files.has(d)||seen.has(d))continue;
 seen.add(d);
 const m=rd(path.join(maps,d+'.json.gz')),s=m.streams.find(r=>r.type==='DisplayLists__ZLB'),all=P.streams(raw),model=build(P.readBody(raw).parsed);
 for(const [j,part] of s.parts.entries()){
  const b=Buffer.concat(part.chunks.map(([a,z])=>zlib.inflateSync(all[s.name].subarray(a+8,z))));
  for(const f of extractDisplayLists(b,true).faces){
   const off=refsMap.get([d,s.id,j,f.geometryEnd].join(':'));if(!off)continue;
   const id=faceMap.get([d,s.id,j,off[1][1]].join(':'));if(id==null)continue;
   const nf=model.faces.find(r=>r.displayId===id);if(nf?.surface.type!=='bspline')continue;
   const uv=Array.from({length:f.vertexCount},(_,i)=>off.map(([x])=>b.readFloatLE(x+16+4*i)));
   const decoded=extractDisplayLists(b,true).faces;
   for(const e of new Set(f.edgeAnnotations.map(a=>a.id).filter(Boolean))){
    const here=new Map();
    for(const a of f.edgeAnnotations.filter(x=>x.id===e))for(const i of a.vertices){
     const p=Array.from(f.vertices.slice(i*3,i*3+3));
     const q=surfaceEval(nf.surface,...uv[i]).p,delta=Math.hypot(...p.map((x,j)=>x-q[j]));
     if(delta>1e-5)here.set(p.join(','),p);
    }
    if(!here.size)continue;
    const other=model.faces.filter(ff=>ff.displayId!==id&&ff.loops.some(l=>l.coedges.some(c=>model.edges.get(c.edge).displayId===e)));
    const candidates=decoded.filter(ff=>ff.geometryEnd!==f.geometryEnd &&
                                      ff.edgeAnnotations.some(x=>x.id===e));
    if(other.length!==1 || candidates.length!==1){
     result.push([d,s.id,j,id,e,here.size,{unjoined:true,native:other.length,display:candidates.length}]);
     continue;
    }
    const [ff]=candidates;
    const surf=other[0].surface;
    const neighbor=new Set(ff.edgeAnnotations.filter(x=>x.id===e).flatMap(x=>x.vertices));
    const check=new Set();
    for(const i of neighbor){
     const q=Array.from(ff.vertices.slice(3*i,3*i+3));
     if(here.has(q.join(',')))check.add(q.join(','));
    }
    const sub=(a,b)=>a.map((x,i)=>x-b[i]);
    const dot=(a,b)=>a.reduce((z,x,i)=>z+x*b[i],0);
    let distance;
    if(surf.type==='cylinder'){
     distance=p=>{
      const X=sub(p,surf.p),h=dot(X,surf.a);
      return Math.abs(Math.hypot(...X.map((x,i)=>x-h*surf.a[i]))-surf.r);
     };
    }else if(surf.type==='plane'){
     distance=p=>Math.abs(dot(sub(p,surf.p),surf.n));
    }
    const dd=distance?[...here.values()].map(distance):[];
    result.push([d,s.id,j,id,e,here.size,{adjacentNativeFace:other[0].displayId,
                 adjacentSurface:surf.type,otherOffsets:ff.geometryEnd,
                 sharedExact:check.size,distanceChecked:dd.length,distanceNear1um:dd.filter(x=>x<=1e-6).length,
                 minDistanceMetres:dd.length?Math.min(...dd):null,maxDistanceMetres:dd.length?Math.max(...dd):null}]);
   }
  }
 }
}

result.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[2]-b[2]||a[3]-b[3]||a[4]-b[4]);
const totals={};for(const [d,i,j,id,e,n,r] of result){
 const k=r.adjacentSurface??'unjoined';
 const row=totals[k]??(totals[k]={});
 for(const [key,v] of Object.entries({edges:1,positions:n,sharedExact:r.sharedExact??0,
                                      distanceChecked:r.distanceChecked??0,distanceNear1um:r.distanceNear1um??0})){
  row[key]=(row[key]??0)+v;
 }
 if(r.minDistanceMetres!=null){
  row.minDistanceMetres=Math.min(row.minDistanceMetres??Infinity,r.minDistanceMetres);
  row.maxDistanceMetres=Math.max(row.maxDistanceMetres??0,r.maxDistanceMetres);
 }
}
const raw=Buffer.from(JSON.stringify(result));
fs.writeFileSync(out,zlib.gzipSync(raw));
console.log(JSON.stringify({totals,rangesSHA256:sha(raw)},null,2));
