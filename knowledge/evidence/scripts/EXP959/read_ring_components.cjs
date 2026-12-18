'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process');
const [dir,reader,source]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(reader,'src/parasolid/partition')),{build}=require(p.join(reader,'src/brep/native')),
 G=require(p.join(reader,'src/geom/eval'));
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},out=[],want=new Map();
const fullCircle=e=>{
 const c=e.curve.type==='trimmed'?e.curve.basis:e.curve;
 if(c.type!=='circle'||e.v?.length&&e.v[0]!==e.v[1])return null;
 return c;
};
for(const q of JSON.parse(execFileSync('xz',['-dc',source])).cases){
 const n=q.displayMatches[0].rings[0].sectors;
 if(q.boundaryRings!==2)continue;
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
 for(const {q,n} of target){
  const c=F.get(q.face),list=component(q.face);
  out.push({file:id,code:q.code,face:q.face,body:c.f.body,sectors:n,angle:c.s.angle,
            radius:c.rc,normalRadius:c.rn,nativeFaces:M.faces.length,
            component:list,chainRadius:Math.max(...list.map(k=>F.get(k).rc)),
            chainNormalRadius:Math.max(...list.map(k=>F.get(k).rn)),
            chainTypes:list.map(k=>F.get(k).kind)});
 }
}
if(want.size)throw Error('missing checked fixture');
console.log(JSON.stringify(out,null,2));
