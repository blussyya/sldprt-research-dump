'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib');
const src=path.join(path.resolve(process.argv[2]),'src');
const home=path.resolve(process.argv[3]),shard=Number(process.argv[4]),mod=Number(process.argv[5]);
const P=require(path.join(src,'parasolid/partition')),N=require(path.join(src,'brep/native'));
const R=require(path.join(src,'brep/procedural')),S=require(path.join(src,'brep/split'));
const codec={inflateRaw:zlib.inflateRawSync,inflate:zlib.inflateSync};
function incidence(m){
 const F=new Map(m.faces.map(f=>[f.id,f]));
 let single=0,more=0,shells=0,regions=0,seamSingle=0,paths=[];
 for(const b of m.bodies)for(const r of b.regions)if(r.type==='solid'){
  regions++;
  for(const s of r.shells){
   const counts=new Map();shells++;
   for(const [ids,rev] of [[s.faces,false],[s.reversed,true]])for(const id of ids){
    const f=F.get(id);
    for(const l of f.loops)for(const c of l.coedges){
     if(!counts.has(c.edge))counts.set(c.edge,[]);
     counts.get(c.edge).push([f.source??f.id, f.surface.type, c.sense!==rev]);
    }
   }
   for(const [eid,n] of counts){
    single+=n.length===1;more+=n.length>2;
    if(n.length===1){
     const e=m.edges.get(eid);
     if(e.source==='seam')seamSingle++;
     paths.push([e.source==='seam'?'seam':'native',e.curve.type,n[0][1]]);
    }
   }
  }
 }
 return {shells,regions,single,more,seamSingle,paths};
}
const stages=new Map();
for(const f of fs.readdirSync(path.join(home,'logs')).filter(x=>/^step-\d+.jsonl$/.test(x))){
 for(const line of fs.readFileSync(path.join(home,'logs',f),'utf8').trim().split('\n')){
  const q=JSON.parse(line);stages.set(q.id,q);
 }
}
for(const [i,id] of [...stages.keys()].sort().entries()){
 if(i%mod!==shard)continue;
 const q=stages.get(id);
 if(!q.ok)continue;
 const raw=fs.readFileSync(path.join(home,'parts',id+'.sldprt'));
 const all=P.streams(raw,codec);
 const keep=Object.fromEntries(Object.entries(all).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
 const p=P.extractPrimary(raw,keep,codec);
 const m=N.build(P.assemble(keep,p.name,codec,{}).parsed);
 const native=incidence(m);
 const split=incidence(S.split(R.resolve(m,{})));
 console.log(JSON.stringify({id,sha:q.sha,base:native,split}));
}
