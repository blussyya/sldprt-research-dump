'use strict';

const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [reader,whole,...roots]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'),H=require(reader+'/src/container/history');
const D=require(reader+'/src/display'),{build}=require(reader+'/src/brep/native');
const {add,sub,mul,dot,cross,norm,unit,dist}=require(reader+'/src/geom/eval');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const seen=new Set(),counts={},reports=[];
const wanted=new Set(JSON.parse(fs.readFileSync(whole,'utf8')).reports.filter(r=>!r.mixedBoth&&r.savedTriangles>0).map(r=>r.file));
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
const permutations=[[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]];
function graph(faces){
  const V=[],adj=[];
  const vertex=p=>{
    const i=V.findIndex(q=>dist(p,q)<=2e-8);
    if(i>=0)return i;
    V.push(p);adj.push(new Set());return V.length-1;
  };
  for(const face of faces){
    if(face.length!==6)return null;
    const F=face.map(vertex),edges=new Map();
    if(new Set(F).size!==4)return null;
    for(let i=0;i<6;i+=3)for(let j=0;j<3;j++){
      const a=F[i+j],b=F[i+(j+1)%3];
      const k=[a,b].sort((x,y)=>x-y).join(',');
      if(!edges.has(k))edges.set(k,[a,b,0]);
      edges.get(k)[2]++;
    }
    for(const [a,b,n]of edges.values())if(n===1){
      adj[a].add(b);adj[b].add(a);
    }
  }
  return V.length===8&&adj.every(s=>s.size===3)?{V,adj}:null;
}
function measure(A,B){
  const {V,adj}=A,o=V[0],E=[...adj[0]].sort((a,b)=>a-b).map(i=>sub(V[i],o));
  const C=[cross(E[1],E[2]),cross(E[2],E[0]),cross(E[0],E[1])],d=dot(C[0],E[0]);
  const candidates={affine:0,rigid:0,uniformScale:0,translationOnly:0,unchanged:0};
  if(Math.abs(d)<1e-24)return null;
  const coords=V.map(p=>C.map(c=>dot(c,sub(p,o))/d));
  let residual=Infinity,close=Infinity;
  for(const [i,t]of B.V.entries()){
    const ids=[...B.adj[i]].sort((a,b)=>a-b),s=sub(t,o);
    const moved=V.map(v=>add(v,s));
    const T=moved.map(p=>Math.min(...B.V.map(q=>dist(p,q))));
    close=Math.min(close,Math.max(...T));
    if(T.every(n=>n<=2e-8))candidates.translationOnly++;
    for(const seq of permutations){
      const Q=seq.map(k=>sub(B.V[ids[k]],t));
      const errors=coords.map(c=>add(add(add(t,mul(Q[0],c[0])),mul(Q[1],c[1])),mul(Q[2],c[2]))).map(p=>{
        const J=B.V.flatMap((q,j)=>dist(p,q)<=2e-8?[j]:[]);
        return [Math.min(...B.V.map(q=>dist(p,q))),J];
      });
      residual=Math.min(residual,Math.max(...errors.map(p=>p[0])));
      if(!errors.every(q=>q[1].length===1)||new Set(errors.flatMap(q=>q[1])).size!==8)continue;
      candidates.affine++;
      const e=1e-6, ratio=norm(Q[0])/norm(E[0]);
      const directions=E.map(unit), target=Q.map(unit);
      const nearlySameAngles=directions.every((u,i)=>directions.every((v,j)=>Math.abs(dot(v,u)-dot(target[i],target[j]))<e));
      if(!nearlySameAngles||!Q.every((q,j)=>Math.abs(norm(q)-ratio*norm(E[j]))<=4e-8))continue;
      candidates.uniformScale++;
      if(Q.every((q,j)=>Math.abs(norm(q)-norm(E[j]))<=4e-8)){
        candidates.rigid++;
        if(norm(s)<=2e-8&&Q.every((q,j)=>dist(q,E[j])<=2e-8))candidates.unchanged++;
      }
    }
  }
  return {...candidates,affineResidualMetres:residual,translatedResidualMetres:close};
}
function verify(raw,h){
  if(!wanted.has(h))return;
  const all=P.streams(raw,codec),native=Object.fromEntries(Object.entries(all).filter(([k])=>
    !/(DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
  const primary=P.extractPrimary(raw,native,codec),p=P.assemble(native,primary.name,codec,{}).parsed,m=build(p);
  const order=linked(p,m);
  if(!order?.length)throw Error('missing linked order');
  const faces=new Map(m.faces.map(f=>[f.id,f]));
  const triangles=order.map(i=>nativeFace(m,faces.get(i)));
  if(triangles.some(t=>!t))throw Error('unsupported native face');
  const W=D.parseSLDPRT(raw,codec.inflateRaw,codec.inflate).faces;
  const r={file:h,faces:order.length,savedFaces:W.length,rows:[]};
  for(const [i,w]of W.entries()){
    const F=Array.from(w.triangleIndices).map(i=>Array.from(w.vertices.subarray(i*3,i*3+3)));
    const matches=[];
    for(const [j,t]of triangles.entries()){
      if(F.length!==t.raw.length)continue;
      const v=checkOrder(t,F);
      if(!v)continue;
      const ref=t.nEdge===3?[1,2,0]:[2,3,1,1,3,0];
      const g=ref.join(',')===v.join(',');
      const grp=x=>Array.from({length:x.length/3},(_,i)=>x.slice(3*i,3*i+3));
      const diagonals=canon(grp(ref))===canon(grp(v));
      const residual=Math.max(...F.map((p,k)=>dist(p,t.raw[ref.indexOf(v[k])])));
      matches.push({id:order[j],index:j,labels:v,expectedIndices:g,sameUnorientedTriangles:diagonals,
                    exactDirect:samePositions(t.raw,F),exactProjected:samePositions(t.projected,F),
                    positionResidualMetres:residual});
    }
    if(matches.length===1){
      const t=matches[0];
      bump('uniqueFaceMatches');bump('correctFaceOrder',+(i===t.index));
      bump('correctTriangleOrder',+t.expectedIndices);bump('sameTriangleSets',+t.sameUnorientedTriangles);
      bump('exactPositionsRaw',+t.exactDirect);bump('exactPositionsProjected',+t.exactProjected);
    }
    else bump(matches.length?'ambiguousFace':'missingFace');
    r.rows.push([i,w.metadata?.rawId??null,F.length/3,matches]);
  }
  const left=graph(triangles.map(t=>t.raw));
  const right=graph(W.map(f=>Array.from(f.triangleIndices).map(i=>Array.from(f.vertices.subarray(i*3,i*3+3)))));
  const model=Object.entries(all).find(([k,v])=>/ModelStamps$/i.test(k)&&v.length>=8)?.[1];
  const dl=Object.entries(all).find(([k,v])=>/DLUpdateStamp$/i.test(k)&&v.length>=4)?.[1];
  r.modelCounter=model?Buffer.from(model).readUInt32LE(4):null;
  r.cacheCounter=dl?Buffer.from(dl).readUInt32LE(0):null;
  r.affineWitness=left&&right?measure(left,right):null;
  reports.push(r);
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
