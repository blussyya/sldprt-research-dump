'use strict';

const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [reader,...roots]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'),H=require(reader+'/src/container/history');
const D=require(reader+'/src/display'),{build}=require(reader+'/src/brep/native');
const {add,sub,mul,dot,cross,norm,unit}=require(reader+'/src/geom/eval');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const seen=new Set(),counts={},reports=[];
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
function verify(raw,h){
  const all=P.streams(raw,codec),native=Object.fromEntries(Object.entries(all).filter(([k])=>
    !/(DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
  const primary=P.extractPrimary(raw,native,codec),p=P.assemble(native,primary.name,codec,{}).parsed,m=build(p);
  const order=linked(p,m);
  if(!order?.length)return;
  const faces=new Map(m.faces.map(f=>[f.id,f]));
  const triangles=order.map(i=>nativeFace(m,faces.get(i)));
  if(triangles.some(t=>!t))return;
  const generated={};
  for(const k of Object.keys(triangles[0]).filter(q=>q!=='nEdge'))generated[k]=payload(triangles.flatMap(t=>t[k]));
  bump('closedSupportedShell');
  const save=H.saved(Object.keys(native),k=>native[k]),code=save.version??save.history.at(-1)?.version??0;
  // The native arrays above are complete before the saved cache is read.
  const witness=D.parseSLDPRT(raw,codec.inflateRaw,codec.inflate);
  const values=(T,F)=>Array.from(F.triangleIndices).map(i=>Array.from(T.subarray(i*3,i*3+3)));
  const pos=payload(witness.faces.flatMap(f=>values(f.vertices,f)));
  const normals=payload(witness.faces.flatMap(f=>values(f.normals,f)));
  const result={file:h,code,savedConfig:primary.name.match(/Config-(\d+)-Partition$/)?.[1],
                nativeFaces:triangles.length,nativeTriangles:triangles.reduce((a,t)=>a+t.nEdge-2,0),
                nativeQuads:triangles.filter(t=>t.nEdge===4).length,savedTriangles:pos.length/36,measurements:{}};
  for(const [k,b]of Object.entries(generated)){
    const expected=['raw','projected','mixed'].includes(k)?pos:normals;
    const eq=b.equals(expected);
    result.measurements[k]={bytes:b.length,actualDigest:digest(b),witnessDigest:digest(expected),
                            exact:eq,differences:differences(b,expected)};
    bump(k+'Exact',+eq);
  }
  result.mixedBoth=result.measurements.mixed.exact&&result.measurements.positiveZeroNormal.exact;
  bump('mixedExactWithNormals',+result.mixedBoth);
  reports.push(result);
}
for(const root of roots)for(const f of fs.readdirSync(root,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(path.join(root,f)),h=digest(raw);
  if(seen.has(h))continue;seen.add(h);bump('fixtures');
  try{verify(raw,h);}catch{bump('unreadable');}
}
reports.sort((a,b)=>a.file.localeCompare(b.file));
console.log(JSON.stringify({counts,reports},null,1));
