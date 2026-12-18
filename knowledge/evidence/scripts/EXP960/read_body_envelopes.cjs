'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process');
const [dir,reader,source]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(reader,'src/parasolid/partition')),{build}=require(p.join(reader,'src/brep/native')),
 G=require(p.join(reader,'src/geom/eval')),{edgePath}=require(p.join(reader,'src/brep/volume'));
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},out=[],want=new Map();
const fullCircle=e=>{
 const c=e.curve.type==='trimmed'?e.curve.basis:e.curve;
 if(c.type!=='circle'||e.v?.length&&e.v[0]!==e.v[1])return null;
 return c;
};
for(const q of JSON.parse(execFileSync('xz',['-dc',source])).cases){
 const n=q.displayMatches[0].rings[0].sectors;
 if(q.boundaryRings!==2||n<=24)continue;
 if(!want.has(q.file))want.set(q.file,[]);
 want.get(q.file).push({q,n});
}
for(const leaf of fs.readdirSync(dir).filter(s=>/\.sldprt$/i.test(s)).sort()){
 const b=fs.readFileSync(p.join(dir,leaf)),id=createHash('sha256').update(b).digest('hex'),target=want.get(id);
 if(!target)continue;want.delete(id);
 const all=P.streams(b,codec),native=Object.fromEntries(Object.entries(all).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
 const primary=P.extractPrimary(b,native,codec),M=build(P.assemble(native,primary.name,codec,{}).parsed);
 const F=new Map(),E=new Map();
 for(const f of M.faces){
  const s=f.surface,kind=s.type;
  if(kind!=='cone'&&kind!=='cylinder')continue;
  const edges=[...new Set(f.loops.flatMap(l=>l.coedges.map(c=>c.edge)))],R=edges.map(id=>fullCircle(M.edges.get(id)));
  if(R.length<1||R.length>2||R.some(r=>!r||Math.abs(Math.abs(G.dot(r.n,s.a))-1)>1e-12))continue;
  const rc=Math.max(...R.map(r=>r.r)),rn=rc*(kind==='cone'?Math.cos(s.angle):1);
  F.set(f.id,{f,s,kind,edges,rc,rn});
  for(const e of edges){
   if(!E.has(e))E.set(e,[]);
   E.get(e).push(f.id);
  }
 }
 function component(first){
  const seen=new Set(),queue=[first];
  while(queue.length){
   const x=queue.pop();if(seen.has(x))continue;
   seen.add(x);const q=F.get(x);
   for(const e of q.edges)for(const j of E.get(e)){
    const v=F.get(j);
    if(v.f.body!==q.f.body||G.norm(G.cross(v.s.a,q.s.a))>1e-12||
       G.norm(G.cross(G.sub(v.s.p,q.s.p),q.s.a))>1e-9)continue;
    queue.push(j);
   }
  }
  return [...seen].sort((a,b)=>a-b);
 }
 function box(body){
  const faces=M.faces.filter(f=>f.body===body),ids=[...new Set(faces.flatMap(f=>f.loops.flatMap(l=>l.coedges.map(q=>q.edge))))],
   supports=[...new Set(faces.map(f=>f.surface.type))].sort(),curves=new Set(),E=[];
  let bounded=faces.every(f=>['plane','cone','cylinder'].includes(f.surface.type)&&f.loops.length);
  for(const id of ids){
   const edge=M.edges.get(id),basis=edge.curve.type==='trimmed'?edge.curve.basis:edge.curve;
   curves.add(basis.type);
   for(const i of edge.v??[]){const v=M.vertices.get(i);if(v)E.push(v.p);}
   if(basis.type==='line'&&(edge.v?.length??0)>=2)continue;
   if(basis.type!=='circle'&&basis.type!=='ellipse'){bounded=false;continue;}
   let path;
   try{path=edgePath(edge,M.vertices);}catch{bounded=false;continue;}
   const {c,t0,t1}=path,[a,b]=[t0,t1].sort((x,y)=>x-y);
   if(!Number.isFinite(a+b)||b-a>4*Math.PI){bounded=false;continue;}
   const v=c.type==='circle'?[c.r,c.r]:[c.r1,c.r2],Y=G.cross(c.n,c.x);
   E.push(G.curvePoint(c,a),G.curvePoint(c,b));
   for(let j=0;j<3;j++){
    const t=Math.atan2(Y[j]*v[1],c.x[j]*v[0]);
    for(let k=Math.ceil((a-t)/Math.PI);k<=Math.floor((b-t)/Math.PI);k++)E.push(G.curvePoint(c,t+k*Math.PI));
   }
  }
  if(!E.length)return {supports,curves:[...curves].sort(),bounded:false,diagonal:null};
  const dims=[0,1,2].map(k=>Math.max(...E.map(p=>p[k]))-Math.min(...E.map(p=>p[k])));
  return {supports,curves:[...curves].sort(),bounded,diagonal:Math.hypot(...dims)};
 }
 const boxes=new Map();
 for(const {q,n} of target){
  const c=F.get(q.face),list=component(q.face),body=c.f.body;
  if(!boxes.has(body))boxes.set(body,box(body));
  out.push({file:id,code:q.code,face:q.face,body,sectors:n,angle:c.s.angle,radius:c.rc,normalRadius:c.rn,
            component:list,box:boxes.get(body)});
 }

}
if(want.size)throw Error('missing checked fixture');
console.log(JSON.stringify(out,null,2));
