'use strict';

// Compare fixed native FIN starts against unique finite three-corner display faces.
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [reader,...roots]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'),H=require(reader+'/src/container/history'),M=require(reader+'/src/container/modern');
const D=require(reader+'/src/display'),G=require(reader+'/src/geom/eval'),{build}=require(reader+'/src/brep/native');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const files=[],counts={},tuples={},byCode={},seen=new Set();
const {sub,dot,cross,norm,dist}=G;
const E=2e-8,T=1e-18;
const absolute=x=>Math.fround(x)||0;
const key=p=>p.map(absolute).join(',');
const group=p=>p.map(key).sort().join('/');
const base=e=>e?.type==='trimmed'?base(e.basis):e;
function bump(s,n=1){counts[s]=(counts[s]??0)+n;}
function scanFace(m,f){
  if(f.surface?.type!=='plane'||f.loops.length!==1||f.loops[0].coedges.length!==3)return null;
  const E=f.loops[0].coedges.map(q=>{
    const e=m.edges.get(q.edge);
    if(!e||base(e.curve)?.type!=='line'||e.v?.length!==2)return null;
    return q.sense?e.v:[e.v[1],e.v[0]];
  });
  if(E.some(q=>!q)||E.some((q,i)=>q[1]!==E[(i+1)%3][0]))return null;
  const ids=E.map(q=>q[0]);
  if(new Set(ids).size!==3)return null;
  const v=ids.map(i=>m.vertices.get(i)?.p);
  if(v.some(q=>!q))return null;
  const g=cross(sub(v[1],v[0]),sub(v[2],v[0]));
  if(norm(g)<T)return null;
  const n=f.sameSense?f.surface.n:f.surface.n.map(x=>-x);
  const winding=dot(g,n)>0;
  return {f:f.id,body:f.body,ids,v,winding,n};
}
function indexMatch(points,native){
  const ids=points.map(p=>native.v.flatMap((q,i)=>dist(p,q)<=E?[i]:[]));
  return ids.every(r=>r.length===1)&&new Set(ids.flat()).size===3?ids.flat():null;
}
function scan(raw,h){
  const all=P.streams(raw,codec);
  const saved=H.saved(Object.keys(all),k=>all[k]),code=saved.version??saved.history.at(-1)?.version??0;
  const writer=M.displayListsVersion(all)??code;
  const native=Object.fromEntries(Object.entries(all).filter(([k])=>!/(DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
  const source=P.extractPrimary(raw,native,codec), p0=P.assemble(native,source.name,codec,{}).parsed;
  if(p0.error)throw Error('native parse failed');
  const model=build(p0);
  const faces=model.faces.map(f=>scanFace(model,f)).filter(Boolean),I=new Map();
  for(const f of faces){const k=group(f.v);if(!I.has(k))I.set(k,[]);I.get(k).push(f);}
  const display=D.parseSLDPRT(raw,codec.inflateRaw,codec.inflate);
  const one={h:h.slice(0,8),code,writer,configChosenBy:source.chosenBy,nativeTriangles:faces.length,
    displayFaces:display.faces.length,eligibleDisplay:0,ambiguous:0,unmatched:0,toleranceRejected:0,rows:[]};
  for(const [index,f]of display.faces.entries()){
    if(f.triangleIndices.length!==3)continue;
    const P=Array.from(f.triangleIndices).map(i=>Array.from(f.vertices.slice(i*3,i*3+3)));
    if(new Set(P.map(key)).size!==3)continue;
    one.eligibleDisplay++;
    const options=I.get(group(P))??[];
    if(options.length!==1){
      if(options.length>1){one.ambiguous++;continue;}
      one.unmatched++;
      const rough=faces.flatMap(x=>{
        const order=indexMatch(P,x);return order?[[x,order]]:[];
      });
      if(rough.length!==1)continue;
      const [[q,ids]]=rough;
      const residual=Math.max(...P.map((p,j)=>dist(p,q.v[ids[j]])));
      let nearZero=0,other=0;
      for(const [j,p]of P.entries())for(const [axis,k]of p.entries()){
        const v=Math.fround(q.v[ids[j]][axis]);
        if(Object.is(v,k))continue;
        if(Math.abs(v)<1e-12&&Math.abs(k)<1e-12)nearZero++;
        else other++;
      }
      bump('toleranceOnlyShape');bump('toleranceOnlyFixed120',+(ids.join(',')==='1,2,0'));
      if(!one.toleranceRows)one.toleranceRows=[];
      one.toleranceRows.push([index,q.f,q.body,ids,residual,nearZero,other]);
      continue;
    }
    const [chosen]=options,dict=new Map(chosen.v.map((q,i)=>[key(q),i]));
    const ids=P.map(q=>dict.get(key(q)));
    const error=Math.max(...P.map((q,i)=>dist(q,chosen.v[ids[i]])));
    if(error>E){one.toleranceRejected++;continue;}
    const negative=dot(chosen.n,cross(sub(P[1],P[0]),sub(P[2],P[0])))<0;
    const exact=P.every((q,i)=>q.every((x,j)=>Object.is(x,Math.fround(chosen.v[ids[i]][j]))));
    const t=ids.join(',');
    tuples[t]=(tuples[t]??0)+1;
    if(!byCode[writer])byCode[writer]={};
    byCode[writer][t]=(byCode[writer][t]??0)+1;
    one.rows.push([index,chosen.f,chosen.body,ids,chosen.winding,negative,exact,error]);
    bump('nativeMatchedOneTriangle');bump('exactCornerBits',+exact);bump('opposedNativeNormal',+negative);
    bump('fixed120',+(t==='1,2,0'));bump('fixed120Exact',+(t==='1,2,0'&&exact));
  }
  bump('nativeTriangles',faces.length);bump('eligibleDisplay',one.eligibleDisplay);bump('skippedAmbiguous',one.ambiguous);
  return one;
}
for(const root of roots)for(const file of fs.readdirSync(root,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(file)||file.split(path.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(path.join(root,file)),h=createHash('sha256').update(raw).digest('hex');
  if(seen.has(h))continue;seen.add(h);bump('parts');
  try{files.push(scan(raw,h));}catch(e){bump('unreadable');}
}
files.sort((a,b)=>a.h.localeCompare(b.h));
console.log(JSON.stringify({counts,tuples,byCode,files},null,1));
