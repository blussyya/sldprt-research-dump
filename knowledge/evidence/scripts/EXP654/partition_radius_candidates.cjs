'use strict';
// EXP-654. Compare measured dimension centres with the same configuration's native geometry.
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,results]=process.argv.slice(2).map(x=>path.resolve(x));
const {streams,assemble}=require(path.join(reader,'src/parasolid/partition.js'));
const {build}=require(path.join(reader,'src/brep/native.js'));
const {topology}=require(path.join(reader,'src/parasolid/topology.js'));
const {execFileSync}=require('node:child_process');
const src=new Map(), stats={}, rows=[], done=new Set();
const add=k=>{stats[k]=(stats[k]??0)+1;};
const T=1e-9, dot=(a,b)=>a.reduce((n,x,k)=>n+x*b[k],0),sub=(a,b)=>a.map((x,k)=>x-b[k]),dist=(a,b)=>Math.hypot(...sub(a,b));
for(const [d,i,code,start,scalar,r] of JSON.parse(results.endsWith('.xz')?execFileSync('xz',['-dc',results],{maxBuffer:5e6}):fs.readFileSync(results)).records){
 if(!r.isCentre&&!r.axisOnly)continue;
 const key=d+':'+i, a=src.get(key)??[];
 a.push([code,start,scalar,r]);src.set(key,a);
}
for(const dir of ['test files new','test files original','test files online']){
 const a=path.join(root,dir);
 for(const file of fs.readdirSync(a,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(file)||file.split(path.sep).includes('not-a-part'))continue;
  const bytes=fs.readFileSync(path.join(a,file)),h=createHash('sha256').update(bytes).digest('hex'),d=h.slice(0,8);
  if(done.has(d)||![...src.keys()].some(k=>k.startsWith(d+':')))continue;done.add(d);
  const index=JSON.parse(z.gunzipSync(fs.readFileSync(path.join(maps,h+'.json.gz'))));
  const S=streams(bytes);
  let M;
  for(const s of index.streams){
   const r=src.get(d+':'+s.id);
   if(!r)continue;
   const target=s.name.replace(/-ResolvedFeatures$/i,'-Partition');
   try{
    const v=assemble(S,target,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync},{});
    if(v.parsed.error||topology(v.parsed).errors.length)throw Error('native topology did not close');
    M=build(v.parsed);
   }catch{add('nativeReaderStopped');continue;}
   const b=Buffer.from(S[s.name]);
   for(const [release,a,scalar,q] of r){
    const pos=scalar+q.offset,radius=b.readDoubleLE(scalar),p=[0,8,16].map(j=>b.readDoubleLE(pos+j));
    const fs=M.faces.filter(x=>{
     const c=x.surface;
     if(c.type!=='cylinder'||Math.abs(c.r-radius)>T)return false;
     const e=sub(p,c.p),h=dot(e,c.a);
     return Math.hypot(...e.map((x,j)=>x-h*c.a[j]))<=T;
    });
    const basis=e=>{
     let c=e.curve;
     while(c.type==='trimmed')c=c.basis;
     return c;
    };
    const faceEdges=new Map(M.faces.map(f=>[f.id,new Set(f.loops.flatMap(l=>l.coedges.map(c=>c.edge)))]));
    const connected=[...M.edges.values()].filter(e=>M.faces.some(f=>faceEdges.get(f.id).has(e.id)));
    const es=connected.filter(e=>{
     const c=basis(e);
     return c.type==='circle'&&Math.abs(c.r-radius)<=T&&dist(c.c,p)<=T;
    });
    const oppositeRadius=connected.filter(e=>{
     const c=basis(e);
     return c.type==='circle'&&Math.abs(c.r-2*radius)<=T&&dist(c.c,p)<=T;
    });
    const cns=new Set(es.flatMap(e=>M.faces.filter(f=>faceEdges.get(f.id).has(e.id)).map(f=>f.body)));
    const bs=new Set(fs.map(x=>x.body));
    const onBoundaryPlane=fs.filter(f=>M.faces.some(g=>{
     const c=g.surface,t=f.surface;
     if(g.body!==f.body||c.type!=='plane'||Math.abs(Math.abs(dot(c.n,t.a))-1)>1e-10||Math.abs(dot(sub(c.p,p),t.a))>T)return false;
     return es.some(e=>faceEdges.get(f.id).has(e.id)&&faceEdges.get(g.id).has(e.id));
    }));
    const shifted=[pos-2,pos+2].filter(q=>{
     const x=[0,8,16].map(j=>b.readDoubleLE(q+j));
     return connected.some(e=>{const c=basis(e);return c.type==='circle'&&Math.abs(c.r-radius)<=T&&dist(c.c,x)<=T;});
    });
    const kind=q.isCentre?'STEPcentre':'STEPaxisOnly';
    add(kind+'Checked');
    if(es.length===1)add(kind+'OneNativeCircle');
    if(!es.length)add(kind+'NoNativeCircle');
    if(es.some(e=>e.curve.type==='trimmed'))add(kind+'NativeTrimmedCircle');
    if(oppositeRadius.length)add(kind+'OppositeRadiusAtSamePoint');
    if(shifted.length)add(kind+'ShiftedCentreMatch');
    if(es.length>1)add(kind+'SeveralNativeCircles');
    if(cns.size===1)add(kind+'OneCircleBody');
    if(bs.size===1)add(kind+'OneCylinderBody');
    if(onBoundaryPlane.length)add(kind+'AtNativePlaneBoundary');
    rows.push([d,s.id,release,a,pos,kind,es.map(v=>v.id),fs.map(v=>v.id),cns.size,bs.size,onBoundaryPlane.length,M.bodies.length]);
   }
  }
 }
}
console.log(JSON.stringify({stats,rows:rows.sort()},null,2));
