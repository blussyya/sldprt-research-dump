'use strict';

const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,oracle]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native');
const G=require(reader+'/src/geom/eval');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const wanted=new Map();
for(const q of JSON.parse(fs.readFileSync(oracle,'utf8')).cases) {
  if(!wanted.has(q.part))wanted.set(q.part,[]);
  wanted.get(q.part).push(q);
}
const rows=[],miss=[];
const TAU=2*Math.PI;
const mod=x=>((x%TAU)+TAU)%TAU;
function scales(ds,prefix='') {
  const v=[...ds].sort((a,b)=>a-b);
  const [s,m,l]=v;
  const M={minAxis:s,midAxis:m,maxAxis:l,diag:Math.hypot(...v),
           arithmetic:(s+m+l)/3,geometric:Math.cbrt(s*m*l),surfaceScale:Math.sqrt(s*m+m*l+s*l)};
  return Object.fromEntries(Object.entries(M).filter(([,x])=>Number.isFinite(x)&&x>0).map(([k,x])=>[prefix+k,x]));
}
function extent(parsed,q) {
  const M=build(parsed);
  const faces=M.faces.filter(f=>f.body===q.body);
  if(!faces.length)return null;
  const ee=new Set(faces.flatMap(f=>f.loops.flatMap(l=>l.coedges.map(c=>c.edge))));
  const ids=new Set([...ee].flatMap(i=>M.edges.get(i).v??[]));
  const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
  const loAll=[...lo],hiAll=[...hi];
  const grow=(p,l=lo,h=hi)=>p.forEach((v,j)=>{l[j]=Math.min(l[j],v);h[j]=Math.max(h[j],v);});
  for(const i of ids)grow(M.vertices.get(i).p);
  for(const v of M.vertices.values())grow(v.p,loAll,hiAll);
  const ds=lo.map((v,j)=>hi[j]-v);
  const ext=scales(ds,'corners/');
  Object.assign(ext,scales(loAll.map((v,j)=>hiAll[j]-v),'allCorners/'));
  let unknown=0;
  const radii=[],lengths=[];
  for(const i of ee) {
    const edge=M.edges.get(i), cv=edge.curve;
    if(!cv){unknown++;continue;}
    if(cv.type==='line') {
      if(edge.v?.length===2 && edge.v.every(v=>v!==null))lengths.push(Math.hypot(...G.sub(M.vertices.get(edge.v[0]).p,M.vertices.get(edge.v[1]).p)));
      continue;
    }
    if(cv.type!=='circle'&&cv.type!=='ellipse'){unknown++;continue;}
    if(cv.type==='circle')radii.push(cv.r);
    const y=G.unit(G.cross(cv.n,cv.x)),r1=cv.r??cv.r1,r2=cv.r??cv.r2;
    const angle=p=>Math.atan2(G.dot(G.sub(p,cv.c),y)/r2,G.dot(G.sub(p,cv.c),cv.x)/r1);
    if(edge.v?.includes(null)){unknown++;continue;}
    const a=edge.v ? angle(M.vertices.get(edge.v[edge.sameSense?0:1]).p) : 0;
    let span=edge.v ? mod(angle(M.vertices.get(edge.v[edge.sameSense?1:0]).p)-a) : TAU;
    if(edge.v?.[0]===edge.v?.[1])span=TAU;
    if(span<1e-12){unknown++;continue;}
    for(let j=0;j<3;j++) {
      const t=Math.atan2(r2*y[j],r1*cv.x[j]),amp=Math.hypot(r1*cv.x[j],r2*y[j]);
      if(mod(t-a)<=span+1e-12)hi[j]=Math.max(hi[j],cv.c[j]+amp);
      if(mod(t+Math.PI-a)<=span+1e-12)lo[j]=Math.min(lo[j],cv.c[j]-amp);
    }
  }
  if(!unknown && faces.every(f=>['plane','cylinder','cone'].includes(f.surface.type))) {
    Object.assign(ext,scales(lo.map((v,j)=>hi[j]-v),'analyticBoundary/'));
  }
  const bySurf=faces.filter(f=>f.surface.type==='cylinder').map(f=>f.surface.r);
  for(const [k,d]of [['nativeCircleRadius',radii],['nativeCylinderRadius',bySurf],['nativeLineLength',lengths]]) {
    const x=d.filter(y=>Number.isFinite(y)&&y>0).sort((a,b)=>a-b);
    if(x.length) Object.assign(ext,{[k+'/min']:x[0],[k+'/median']:x[Math.floor((x.length-1)/2)],[k+'/max']:x.at(-1)});
  }
  if(q.source?.diagonalMetres)ext['savedDiagonal']=q.source.diagonalMetres;
  return {part:q.part,partition:q.partition,writer:q.writer,body:q.body,scales:ext,unknownEdges:unknown,
          edgeCount:ee.size,surfaces:[...new Set(faces.map(f=>f.surface.type))].sort()};
}
for(const f of fs.readdirSync(root,{recursive:true}).sort()) {
  if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(path.join(root,f)),h=createHash('sha256').update(raw).digest('hex').slice(0,8);
  const cases=wanted.get(h);
  if(!cases)continue;
  wanted.delete(h);
  const streams=Object.fromEntries(Object.entries(P.streams(raw,codec)).filter(([name])=>/Partition$/.test(name)));
  for(const q of cases){
    const s=streams[q.partition],tag=[q.part,q.partition,q.body];
    if(!s){miss.push([tag,'partition']);continue;}
    const p=P.sections(s,0,codec).out.find(x=>x.kind==='partition');
    if(!p){miss.push([tag,'head']);continue;}
    const parsed=XT.parse(p.body,true);
    if(parsed.error){miss.push([tag,'native']);continue;}
    try{const m=extent(parsed,q);if(m)rows.push(m);else miss.push([tag,'body']);}
    catch(e){miss.push([tag,'geometry']);}
  }
}
if(wanted.size)throw Error('fixture absent');
rows.sort((a,b)=>JSON.stringify(a).localeCompare(JSON.stringify(b)));
console.log(JSON.stringify({rows,miss},null,1));
