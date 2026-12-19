'use strict';

const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [reader,scripts,whole,...roots]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'),H=require(reader+'/src/container/history');
const XT=require(reader+'/src/parasolid/xt'),{delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const D=require(reader+'/src/display'),{build}=require(reader+'/src/brep/native');
const {add,sub,mul,dot,cross,norm,unit,dist}=require(reader+'/src/geom/eval');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const seen=new Set(),counts={},reports=[];
const wanted=new Set(JSON.parse(fs.readFileSync(whole,'utf8')).reports.filter(r=>!r.mixedBoth&&!r.measurements.projected.exact&&r.savedTriangles>0).map(r=>r.file));
const bump=(k,n=1)=>counts[k]=(counts[k]??0)+n;
const base=e=>e?.type==='trimmed'?base(e.basis):e;
const digest=b=>createHash('sha256').update(b).digest('hex');

function linked(parsed,m){
  if(m.bodies.length!==1)return null;
  const shells=m.bodies[0].regions.filter(r=>r.type==='solid').flatMap(r=>r.shells).filter(s=>s.faces.length);
  if(shells.length!==1)return null;
  const lookup=new Map(parsed.nodes.map(n=>[n.index,n])),ids=[],seen=new Set(),allowed=new Set(m.faces.map(f=>f.id));
  let p=lookup.get(shells[0].index)?.values.face;
  while(p&&!seen.has(p)){
    const q=lookup.get(p);
    if(q?.type!==14||!allowed.has(q.values.node_id))return null;
    seen.add(p);ids.push(q.values.node_id);p=q.values.next;
  }
  return !p&&ids.length===allowed.size&&new Set(ids).size===ids.length?ids:null;
}
function nativeFace(m,f){
  if(f.surface?.type!=='plane'||f.loops.length!==1||![3,4].includes(f.loops[0].coedges.length))return null;
  const E=f.loops[0].coedges.map(c=>{
    const e=m.edges.get(c.edge);
    if(!e||base(e.curve)?.type!=='line'||e.v?.length!==2)return null;
    return c.sense?e.v:[e.v[1],e.v[0]];
  });
  const nEdge=E.length;
  if(E.some(x=>!x)||E.some((q,i)=>q[1]!==E[(i+1)%nEdge][0]))return null;
  const K=E.map(q=>q[0]);
  if(new Set(K).size!==nEdge)return null;
  const V=K.map(k=>m.vertices.get(k).p);
  const winding=cross(sub(V[1],V[0]),sub(V[2],V[0]));
  if(norm(winding)<=1e-18)return null;
  const o=f.surface.p,x=f.surface.x,n=f.surface.n,y=unit(cross(n,x)),out=f.sameSense?n:mul(n,-1);
  if(dot(winding,out)<=0)return null;
  const chart=p=>{
    const q=sub(p,o);
    return add(add(o,mul(x,dot(q,x))),mul(y,dot(q,y)));
  };
  const order=nEdge===3?[1,2,0]:[2,3,1,1,3,0];
  if(nEdge===4&&!V.every((p,i)=>dot(out,cross(sub(V[(i+1)%4],p),sub(V[(i+2)%4],V[(i+1)%4])))>1e-18))return null;
  return {nEdge,raw:order.map(k=>V[k]),projected:order.map(k=>chart(V[k])),mixed:order.map(k=>nEdge===3?chart(V[k]):V[k]),
          normal:order.map(()=>out),positiveZeroNormal:order.map(()=>out.map(x=>x===0?0:x)),unitNormal:order.map(()=>unit(out)),triangleNormal:order.map(()=>unit(winding))};
}
function payload(v){
  const a=Buffer.alloc(v.length*12);
  for(const [i,p]of v.entries())for(const [j,x]of p.entries())a.writeFloatLE(x,i*12+j*4);
  return a;
}
function differences(a,b){
  if(a.length!==b.length)return null;
  let n=0, max=0;
  for(let i=0;i<a.length;i+=4){
    if(a.readUInt32LE(i)===b.readUInt32LE(i))continue;
    n++;
    max=Math.max(max,Math.abs(a.readFloatLE(i)-b.readFloatLE(i)));
  }
  return {different:n,max};
}
function samePositions(a,b){
  return a.length===b.length&&a.every((p,i)=>p.every((x,j)=>Object.is(Math.fround(x),b[i][j])));
}
function canon(t){
  return t.map(p=>[...p].sort((a,b)=>a-b).join(',')).sort().join('/');
}
function checkOrder(t,q){
  const vertices=t.nEdge===3?[t.raw[2],t.raw[0],t.raw[1]]:[t.raw[5],t.raw[2],t.raw[0],t.raw[1]];
  const labels=q.map(p=>vertices.flatMap((v,i)=>dist(p,v)<=2e-8?[i]:[]));
  if(!labels.every(x=>x.length===1)||new Set(labels.flat()).size!==vertices.length)return null;
  return labels.flat();
}
function verify(raw,h){
  if(!wanted.has(h))return;
  const all=P.streams(raw,codec),native=Object.fromEntries(Object.entries(all).filter(([k])=>
    !/(DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
  const primary=P.extractPrimary(raw,native,codec);
  const W=D.parseSLDPRT(raw,codec.inflateRaw,codec.inflate).faces.map(w=>
    Array.from(w.triangleIndices).map(i=>Array.from(w.vertices.subarray(i*3,i*3+3))));
  const result={file:h,active:primary.name.match(/Config-(\d+)-Partition$/)?.[1],witnessFaces:W.length,candidates:[]};
  if(!W.length)return;
  function run(parsed,config,partition,replay){
    let m;
    try{m=build(parsed);}catch{return;}
    const order=linked(parsed,m);
    if(!order?.length)return;
    const F=new Map(m.faces.map(f=>[f.id,f]));
    const triangles=order.map(i=>nativeFace(m,F.get(i)));
    if(triangles.some(t=>!t))return;
    const pairs=W.map(f=>triangles.flatMap((t,j)=>f.length===t.raw.length&&checkOrder(t,f)?[j]:[]));
    const unique=pairs.filter(x=>x.length===1).map(x=>x[0]);
    const result0={config,partition,replay,nativeFaces:order.length,cornerMatches:unique.length,
                   uniqueMatches:new Set(unique).size,linkedMatches:pairs.filter((a,i)=>a.length===1&&a[0]===i).length};
    if(unique.length===W.length&&new Set(unique).size===W.length&&order.length===W.length){
      for(const k of ['raw','projected','mixed','positiveZeroNormal']){
        if(k==='positiveZeroNormal')continue;
        result0[k+'InLinkedOrder']=triangles.every((t,j)=>samePositions(t[k],W[j]));
        result0[k+'WithMeasuredFaceOrder']=W.every((v,j)=>samePositions(triangles[unique[j]][k],v));
      }
    }
    result.candidates.push(result0);
  }
  const allNames=Object.keys(native).filter(k=>/(^|\/)Config-\d+-Partition$/.test(k));
  if(native.Partition)allNames.push('Partition');
  for(const key of allNames){
    const config=+(key.match(/Config-(\d+)-Partition$/)?.[1]??0);
    try{const q=P.assemble(native,key,codec,{}).parsed;if(!q.error)run(q,config,'assembled',null);}catch{}
    const S=P.sections(native[key],0,codec).out;
    for(const [i,section]of S.entries()){
      if(section.kind!=='partition')continue;
      const bytes=Buffer.from(section.body),parsed=XT.parse(bytes,true);
      if(parsed.error)continue;
      run(parsed,config,i,null);
      if(S[i+1]?.kind!=='deltas')continue;
      const collect=[];
      const d=delta(Buffer.from(S[i+1].body),{bytes,parsed},XT,(g,L)=>collect.push([g.id,[...L.values()]]));
      if(d.error||Object.keys(d.mismatch??{}).length){bump('unverifiedHistory');continue;}
      for(const [id,nodes]of collect)run({...parsed,nodes},config,i,id);
    }
  }
  bump('parts');
  bump('candidateStates',result.candidates.length);
  bump('anyFullGeometry',+result.candidates.some(r=>r.uniqueMatches===W.length&&r.nativeFaces===W.length));
  bump('anyExactLinked',+result.candidates.some(r=>r.mixedInLinkedOrder||r.projectedInLinkedOrder));
  bump('anyExactReordered',+result.candidates.some(r=>r.mixedWithMeasuredFaceOrder||r.projectedWithMeasuredFaceOrder));
  reports.push(result);
}
for(const root of roots)for(const f of fs.readdirSync(root,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(path.join(root,f)),h=digest(raw);
  if(seen.has(h))continue;seen.add(h);
  if(wanted.has(h))verify(raw,h);
}
if(reports.length!==wanted.size)throw Error('fixture missing');
reports.sort((a,b)=>a.file.localeCompare(b.file));
console.log(JSON.stringify({counts,reports},null,1));
