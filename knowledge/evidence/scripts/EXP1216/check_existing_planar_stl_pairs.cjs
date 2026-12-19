'use strict';

const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [reader,measurements,knownPairs,...roots]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'),H=require(reader+'/src/container/history');
const D=require(reader+'/src/display'),{build}=require(reader+'/src/brep/native');
const {add,sub,mul,dot,cross,norm,unit}=require(reader+'/src/geom/eval');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const seen=new Set(),counts={},reports=[];
const studied=new Set(JSON.parse(fs.readFileSync(measurements,'utf8')).reports.filter(r=>r.mixedBoth).map(r=>r.file));
const proven=new Map(JSON.parse(fs.readFileSync(knownPairs,'utf8')).records.map(r=>[r.file,r.stl]));
const noPair=[];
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
function packSTL(order,variant){
  const T=order.flatMap(F=>{
    const p=F[variant.position];
    return Array.from({length:p.length/3},(_,i)=>p.slice(i*3,i*3+3));
  });
  const raw=Buffer.alloc(4+50*T.length);
  raw.writeUInt32LE(T.length);
  for(const [i,t]of T.entries()){
    const A=t.map(p=>p.map(x=>Math.fround(1000*(variant.castMetres?Math.fround(x):x))));
    const v=cross(sub(A[1],A[0]),sub(A[2],A[0])),length=norm(v);
    const N=v.map(x=>x/length);
    const n=N.map(x=>variant.positiveZero&&x===0?0:x);
    for(const [j,v]of [...n,...A.flat()].entries())raw.writeFloatLE(v,4+50*i+4*j);
  }
  return raw;
}
function positions(a,b){
  if(a.length!==b.length)return false;
  for(let i=4;i<a.length;i+=50)if(!a.subarray(i+12,i+48).equals(b.subarray(i+12,i+48)))return false;
  return true;
}
function verify(raw,stl,h){
  const all=P.streams(raw,codec),native=Object.fromEntries(Object.entries(all).filter(([k])=>
    !/(DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
  const primary=P.extractPrimary(raw,native,codec),p=P.assemble(native,primary.name,codec,{}).parsed,m=build(p);
  const order=linked(p,m);
  if(!order?.length)return;
  const F=new Map(m.faces.map(f=>[f.id,nativeFace(m,f)]));
  if([...F.values()].some(r=>!r))return;
  const node=[...F.values()],shell=order.map(id=>F.get(id));
  const swap=A=>A.length===6?[...A.slice(0,4),A[5],A[4]]:A;
  const save=H.saved(Object.keys(native),k=>native[k]),code=save.version??save.history.at(-1)?.version??0;
  const shapes={linked:shell,linkedSwap:swap(shell),nativeTable:node,nativeTableSwap:swap(node)};
  const actual=stl.subarray(80),stlId=digest(stl);
  const valid=stl.length>=84&&stl.length===84+50*stl.readUInt32LE(80);
  if(!valid){bump('nonBinaryWitness');return;}
  const storedIds=m.faces.map(f=>f.id);
  const result={file:h,stl:stlId,verifiedExport:proven.get(h)===stlId,code,
                linkedEqualsLastPairSwap:order.every((id,i)=>id===swap(storedIds)[i]),
                triangles:stl.readUInt32LE(80),results:{}};
  bump('checked');
  bump('verifiedExport',+result.verifiedExport);
  for(const [k,A]of Object.entries(shapes))for(const position of ['raw','projected','mixed'])for(const castMetres of [false,true])for(const positiveZero of [false,true]){
    const r=packSTL(A,{position,castMetres,positiveZero});
    const key=[k,position,castMetres?'castMetres':'castMillimetres',positiveZero?'positiveZeros':'naturalZeros'].join('/');
    const full=r.equals(actual),pos=positions(r,actual);
    if(!full&&!pos)continue;
    result.results[key]={full,pos,digest:digest(r)};
    bump(key+' positions',+pos);bump(key+' payload',+full);
  }
  reports.push(result);
}
const hasPair=new Set();
for(const root of roots)for(const f of fs.readdirSync(root,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
  const at=path.join(root,f),raw=fs.readFileSync(at),h=digest(raw);
  if(!studied.has(h))continue;
  const dir=path.dirname(at),n=path.parse(at).name.toLowerCase()+'.stl';
  const match=fs.readdirSync(dir).find(v=>v.toLowerCase()===n);
  if(!match)continue;
  hasPair.add(h);
  const stl=fs.readFileSync(path.join(dir,match)),key=h+'/'+digest(stl);
  if(seen.has(key))continue;
  seen.add(key);
  verify(raw,stl,h);
}
for(const h of studied)if(!hasPair.has(h))noPair.push(h);
reports.sort((a,b)=>a.file.localeCompare(b.file));
console.log(JSON.stringify({counts,studied:studied.size,noPair:noPair.sort(),reports},null,1));
