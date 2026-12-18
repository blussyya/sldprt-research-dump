'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [dir,reader,known,out]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(reader,'src/parasolid/partition')),{build}=require(p.join(reader,'src/brep/native')),
 {fromNative}=require(p.join(reader,'src/step/export'));
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},want=new Map(),result=[];
for(const r of JSON.parse(fs.readFileSync(known))){
 if(!want.has(r.file))want.set(r.file,new Set());
 want.get(r.file).add(r.body);
}
for(const leaf of fs.readdirSync(dir).filter(x=>/\.sldprt$/i.test(x)).sort()){
 const b=fs.readFileSync(p.join(dir,leaf)),h=createHash('sha256').update(b).digest('hex');
 if(!want.has(h))continue;
 const all=P.streams(b,codec),native=Object.fromEntries(Object.entries(all).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
 const q=P.extractPrimary(b,native,codec),M=build(P.assemble(native,q.name,codec,{}).parsed);
 for(const i of want.get(h)){
  const faces=M.faces.filter(f=>f.body===i),ids=new Set(faces.map(f=>f.id));
  const bodies=M.bodies.filter(b=>b.regions.some(r=>r.shells.some(s=>s.faces.some(j=>ids.has(j))||s.reversed.some(j=>ids.has(j)))));
  const keys=new Set(faces.flatMap(f=>f.loops.flatMap(l=>l.coedges.map(x=>x.edge))));
  const edges=new Map([...M.edges].filter(([i])=>keys.has(i)));
  const vertexIds=new Set([...edges.values()].flatMap(e=>e.v??[]));
  for(const f of faces)for(const l of f.loops)if(l.vertex!=null)vertexIds.add(l.vertex);
  const vertices=new Map([...M.vertices].filter(([i])=>vertexIds.has(i)));
  const row={file:h,body:i,nativeFaces:faces.length};
  try{
   if(bodies.length!==1)throw Error('body lookup not unique');
   const x=fromNative({...M,faces,bodies,edges,vertices},{name:h.slice(0,8)});
   fs.writeFileSync(p.join(out,h+':'+i+'.step'),x.text);
   row.uncertaintyMM=x.report.uncertaintyMM;
   row.fit=x.report.maxError;
  }catch(e){row.error=String(e.message).split('\n')[0].replace(/\d+/g,'#');}
  result.push(row);
 }
 want.delete(h);
}
if(want.size)throw Error('missing checks');
console.log(JSON.stringify(result,null,2));
