'use strict';

const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [reader,...roots]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(reader+'/src/parasolid/partition'),H=require(reader+'/src/container/history'),M=require(reader+'/src/container/modern');
const D=require(reader+'/src/display'),{build}=require(reader+'/src/brep/native');
const {cross,dot,sub,dist,norm}=require(reader+'/src/geom/eval');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const seen=new Set(), rows=[], counts={}, byShape={}, orders={};
const posKey=p=>p.map(x=>Math.fround(x)||0).join(',');
const key=points=>[...new Set(points.map(posKey))].sort().join('/');
const base=e=>e?.type==='trimmed'?base(e.basis):e;
function bump(k,n=1){counts[k]=(counts[k]??0)+n;}
function polygon(f,m){
  if(f.surface?.type!=='plane'||f.loops.length!==1)return null;
  const loop=f.loops[0].coedges,n=loop.length;
  if(n<5||n>32)return null;
  const Edges=loop.map(q=>{
    const e=m.edges.get(q.edge);
    if(!e||base(e.curve)?.type!=='line'||e.v?.length!==2)return null;
    return q.sense?e.v:[e.v[1],e.v[0]];
  });
  if(Edges.some(x=>!x)||Edges.some((q,i)=>q[1]!==Edges[(i+1)%n][0]))return null;
  const ids=Edges.map(x=>x[0]);
  if(new Set(ids).size!==n)return null;
  const V=ids.map(i=>m.vertices.get(i)?.p);
  if(V.some(x=>!x)||new Set(V.map(posKey)).size!==n)return null;
  const N=f.surface.n,turn=dot(N,cross(sub(V[1],V[0]),sub(V[2],V[1])));
  if(Math.abs(turn)<=1e-18)return null;
  const sign=Math.sign(turn);
  for(let i=0;i<n;i++){
    const j=(i+1)%n;
    for(let k=0;k<n;k++){
      if(k===i||k===j)continue;
      if(sign*dot(N,cross(sub(V[j],V[i]),sub(V[k],V[i])))<=1e-18)return null;
    }
  }
  return {id:f.id,body:f.body,V,n,plane:f.surface,vertexIds:ids,edgeIds:loop.map(x=>x.edge),outward:(turn>0)===f.sameSense};
}
function zig(n,start,sign){
  const q=[start];
  for(let i=1;i<n;i++)q.push((start+sign*(i%2===1?(i+1)/2:-i/2)+n)%n);
  const out=[];
  for(let i=2;i<n;i++)out.push(...(i%2===0?[q[i-2],q[i-1],q[i]]:[q[i-1],q[i-2],q[i]]));
  return out;
}
const sequence=v=>v.join(',');
function projectionTests(f, vertexOrder, chosen){
  if(vertexOrder.length!==f.n||new Set(vertexOrder).size!==f.n)return null;
  const vs=f.V.map(p=>sub(p,f.V[0])), N=f.plane.n, X=f.plane.x, Y=cross(N,X);
  const uv=vs.map(v=>[dot(v,X),dot(v,Y)]);
  const w=vertexOrder.slice(1).map((j,i)=>uv[j].map((x,a)=>x-uv[vertexOrder[i]][a]));
  const half=Math.PI/2,tau=2*Math.PI;
  const a=w.flatMap(p=>[Math.atan2(p[1],p[0])-half,Math.atan2(p[1],p[0])+half])
    .map(x=>(x+tau)%tau).sort((a,b)=>a-b);
  const eps=Math.max(...vs.map(norm))*1e-12;
  // Test both interval interiors and tied projections at their endpoints.
  const monotone=a.some((x,i)=>[x,(x+(a[i+1]??(a[0]+tau)))/2].some(c=>
    w.every(p=>p[0]*Math.cos(c)+p[1]*Math.sin(c)>=-eps)));
  const axes={planeX:X,planeY:Y,worldX:[1,0,0],worldY:[0,1,0],worldZ:[0,0,1]};
  for (let i=0;i<f.n;i++){
    const v=sub(vs[(i+1)%f.n],vs[i]);axes['edge'+i]=v;axes['acrossEdge'+i]=cross(N,v);
  }
  const hits=[];
  for(const [k,a] of Object.entries(axes)){
    const n=norm(a);
    const d=vertexOrder.slice(1).map((j,i)=>dot(sub(vs[j],vs[vertexOrder[i]]),a));
    if(n>0&&d.some(x=>x>eps*n)&&d.every(x=>x>=-eps*n))hits.push(k+'+');
    if(n>0&&d.some(x=>x< -eps*n)&&d.every(x=>x<=eps*n))hits.push(k+'-');
  }
  const wanted=vertexOrder[0], outcomes={};
  const extreme=(vals,high)=>Math.abs(vals[wanted]-(high?Math.max(...vals):Math.min(...vals)))<=eps;
  const extremeFixed=(vals,high)=>vals.reduce((i,x,j)=>((high && x>vals[i]+eps)||(!high&&x<vals[i]-eps))?j:i,0)===wanted;
  for(const [k,a]of Object.entries(axes)){
    const vals=vs.map(v=>dot(v,a));
    outcomes[k+' min']=+extreme(vals,false);outcomes[k+' max']=+extreme(vals,true);
    outcomes[k+' first min']=+extremeFixed(vals,false);outcomes[k+' first max']=+extremeFixed(vals,true);
  }
  for(const [k,vals] of Object.entries({VertexId:f.vertexIds,EdgeId:f.edgeIds})){
    outcomes[k+' min']=+(vals[wanted]===Math.min(...vals));
    outcomes[k+' max']=+(vals[wanted]===Math.max(...vals));
  }
  const lengths=vs.map((v,j)=>dist(v,vs[(j+1)%f.n]));
  outcomes['short following edge']=+extreme(lengths,false);
  outcomes['long following edge']=+extreme(lengths,true);
  if(chosen.length===1){
    const [[k,side]]=chosen,d=[];
    for(let i=0;i<f.n;i++){
      const seq=zig(f.n,i,side);
      const diag=new Set();
      for(let j=0;j<seq.length;j+=3)for(let l=0;l<3;l++){
        const a=seq[j+l], b=seq[j+(l+1)%3];
        if(Math.abs(a-b)>1&&Math.abs(a-b)!==f.n-1)diag.add([a,b].sort((a,b)=>a-b).join(','));
      }
      d.push([...diag].map(x=>x.split(',').map(Number)).map(([a,b])=>dist(vs[a],vs[b])));
    }
    for(const [metric, fn]of Object.entries({sum:q=>q.reduce((a,b)=>a+b,0),maximum:q=>Math.max(...q),squares:q=>Math.hypot(...q)}))
      outcomes['shortest diagonal '+metric]=+(Math.abs(fn(d[k])-Math.min(...d.map(fn)))<=eps);
  }
  return {monotone,hits,outcomes};
}

function compareNative(raw,h){
  const all=P.streams(raw,codec),save=H.saved(Object.keys(all),k=>all[k]);
  const code=save.version??save.history.at(-1)?.version??0;
  const writer=M.displayListsVersion(all)??code;
  const source=Object.fromEntries(Object.entries(all).filter(([k])=>!/(DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
  const p=P.extractPrimary(raw,source,codec), m=build(P.assemble(source,p.name,codec,{}).parsed);
  const idx=new Map(),counts0={};
  for(const f of m.faces){
    const q=polygon(f,m);
    if(!q)continue;
    const k=key(q.V);
    if(!idx.has(k))idx.set(k,[]);
    idx.get(k).push(q);bump('nativeConvexPolygons');
    counts0[q.n]=(counts0[q.n]??0)+1;
  }
  if(!idx.size)return null;
  const saved=D.parseSLDPRT(raw,codec.inflateRaw,codec.inflate),res=[];
  for(const [i,F]of saved.faces.entries()){
    const V=Array.from(F.triangleIndices).map(i=>[0,1,2].map(j=>F.vertices[3*i+j]));
    const N=new Set(V.map(posKey)).size;
    if(N<5||N>32||V.length!==3*(N-2))continue;
    bump('eligibleDisplayNoExtraVertices');
    const q=idx.get(key(V))??[];
    if(q.length!==1){bump(q.length?'ambiguous':'missingCornerSet');continue;}
    const [f]=q, map=new Map(f.V.map((x,j)=>[posKey(x),j]));
    const labels=V.map(x=>map.get(posKey(x)));
    if(V.some((x,k)=>dist(x,f.V[labels[k]])>2e-8)){bump('beyondPositionBar');continue;}
    const observed=sequence(labels), baseline=sequence(zig(N,Math.floor(N/2),1));
    const exact=V.every((x,k)=>x.every((v,j)=>Object.is(v,Math.fround(f.V[labels[k]][j]))));
    const possible=[];
    for(let start=0;start<N;start++)for(const sign of [-1,1])
      if(sequence(zig(N,start,sign))===observed)possible.push([start,sign]);
    const storedOrder=Array.from({length:F.vertexCount},(_,j)=>map.get(posKey([0,1,2].map(k=>F.vertices[3*j+k]))));
    const projection=F.stripLengths.length===1?projectionTests(f,storedOrder,possible):null;
    const n0=byShape[N]??={matched:0,baseline:0,baselineBits:0,anyZig:0,oneStrip:0};
    n0.matched++;
    n0.baseline+=+(baseline===observed);n0.baselineBits+=+(baseline===observed&&exact);
    n0.anyZig+=+Boolean(possible.length);n0.oneStrip+=+(F.stripLengths.length===1);
    if(orders[N]===undefined)orders[N]={};
    orders[N][observed]=(orders[N][observed]??0)+1;
    res.push([i,f.id,N,f.outward,F.stripLengths.length,labels,possible,exact,baseline===observed,projection]);
  }
  return {h:h.slice(0,8),code,writer,nativeShapes:counts0,rows:res};
}
for(const root of roots)for(const f of fs.readdirSync(root,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(path.join(root,f)),h=createHash('sha256').update(raw).digest('hex');
  if(seen.has(h))continue;seen.add(h);bump('parts');
  try{const q=compareNative(raw,h);if(q)rows.push(q);}catch{bump('unreadable');}
}
rows.sort((a,b)=>a.h.localeCompare(b.h));
console.log(JSON.stringify({counts,byShape,orders,rows},null,1));
