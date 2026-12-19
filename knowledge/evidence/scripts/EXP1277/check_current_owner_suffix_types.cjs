'use strict';

const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scripts,report]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflateRaw:zlib.inflateRawSync,inflate:zlib.inflateSync};
const W=new Map(),out=[],C={};
const bump=(k,n=1)=>C[k]=(C[k]??0)+n;
const shifts=[-4,-2,0,2,4],key=(id,sec)=>id+':'+(sec>>>0);
for(const [h,c,i,a,z,left,right] of JSON.parse(fs.readFileSync(report))){
 if(!W.has(h))W.set(h,new Map());
 if(!W.get(h).has(i))W.get(h).set(i,[]);
 W.get(h).get(i).push({h,c,i,a,z,left,right});
}
function names(nodes,wanted){
 const N=new Map(nodes.map(n=>[n.index,n])),out=[];
 for(const a of nodes){
  if(a.type!==81)continue;
  const label=N.get(N.get(a.values.definition)?.values.identifier)?.values.string;
  if(!['FACE_ID_2001','EDGE_ID_2001','VERTEX_ID_2001'].includes(label))continue;
  const ob=N.get(a.values.owner),w=N.get(a.values.fields[2])?.values.values;
  if(!ob||!w||w.length<5||!wanted.has(w[1]))continue;
  if(ob.name!==label.split('_')[0])continue;
  out.push({id:w[1],sec:w[2]>>>0,type:w[0],scope:label,element:ob.values.node_id??ob.index,
            suffix:Array.from(w).slice(4)});
 }
 return out;
}
function targets(q,b){
 return shifts.map(s=>{
  const p=q.a+s;
  if(p<0||p>=q.z)return [];
  return Array.from({length:Math.min(12,Math.floor((q.z-p)/4))},(_,i)=>b.readInt32LE(p+4*i));
 });
}
function compare(q,rr,b){
 const s=targets(q,b),found=shifts.map(()=>new Map()),stampControl=shifts.map(()=>0),totals=new Set();
 let matchesOwner=0,matchesParent=0;
 for(const [part,change,row] of rr){
  if(row.id!==q.owner)continue;
  matchesParent++;
  if(row.sec!==q.seconds){
   if(row.suffix.every((w,j)=>w===s[2][j]))stampControl[2]++;
   continue;
  }
  matchesOwner++;
  totals.add([part,change].join(':'));
  for(const [k,match] of s.entries())
   if(row.suffix.length<=match.length&&row.suffix.every((x,j)=>x===match[j])){
     const type=[row.scope,row.type,row.suffix.length],id=type.join(':')+':'+row.element;
     const prev=found[k].get(id);
     if(prev)prev[4]++;
     else found[k].set(id,[...type,row.element,1]);
   }
 }
 const exact=[...found[2].values()];
 const typeWidths=[...new Set(exact.map(x=>x.slice(0,3).join(':')))];
 const shifted=found.map(x=>x.size);
 const tip=typeWidths.length===1&&!shifted.some((n,i)=>i!==2&&n);
 return {matchesOwner,matchesParent,primaryStates:totals.size,accepted:tip,
         types:typeWidths,exact,shifted,shiftTypes:found.map(x=>[...new Set([...x.values()].map(t=>t.slice(0,3).join(':')))].sort()),wrongSecondSameFeature:stampControl[2]};
}
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(root,rel)),h=createHash('sha256').update(raw).digest('hex'),Q=W.get(h);
 if(!Q)continue;
 W.delete(h);
 const M=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps,h+'.json.gz'))));
 const all=P.streams(raw,codec);
 for(const [i,qs] of Q){
  const scope=M.streams.find(x=>x.id===i).name;
  const b=Buffer.from(all[scope]);
  const want=new Set(),physical=[];
  for(const q of qs){
   const a=q.a;
   const doc=b.readUInt16LE(a-10),outer=b.readUInt16LE(a-16),fr=b.readUInt16LE(a-12);
   if(outer<32768||fr<32768||fr===65535||outer===65535||!doc){bump('unframed');continue;}
   q.owner=b.readUInt32LE(a-8);q.seconds=b.readUInt32LE(a-4);
   want.add(q.owner); physical.push(q);
  }
  if(!physical.length)continue;
  const k=scope.replace('-ResolvedFeatures','-Partition');
  const p=all[k]??(scope.endsWith('Config-0-ResolvedFeatures')&&M.streams.filter(s=>s.type==='Config-N-ResolvedFeatures').length===1?all.Partition:null);
  const found=[];
  if(p){
   const states=P.sections(p,0,codec).out;
   for(const [u,t] of states.entries()){
    if(t.kind!=='partition')continue;
    const bytes=Buffer.from(t.body),parsed=XT.parse(bytes,true);
    if(parsed.error)continue;
    for(const n of names(parsed.nodes,want))found.push([u,null,n]);
    const next=states[u+1];
    if(next?.kind!=='deltas')continue;
    const patch=[];
    const j=delta(Buffer.from(next.body),{bytes,parsed},XT,
        (g,live)=>patch.push(...names([...live.values()],want).map(n=>[u,g.id,n])));
    if(!j.error&&!Object.keys(j.mismatch??{}).length)found.push(...patch);
   }
  }
  for(const q of physical){
   const R=compare(q,found,b);
   bump('scoped');bump('hasNativePart',Boolean(p));
   bump('hasIdentity',R.matchesOwner>0);
   bump('foundAny',R.exact.length>0);
   bump('accepted',R.accepted);
   bump('acceptedEdge',R.accepted&&R.types[0].startsWith('EDGE'));
   bump('acceptedVertex',R.accepted&&R.types[0].startsWith('VERTEX'));
   bump('acceptedBytes',R.accepted?4*Number(R.types[0].split(':').at(-1)):0);
   out.push({file:h,code:q.c,stream:i,at:q.a,end:q.z,right:q.right,owner:q.owner,...R});
  }
 }
}
assertNoMissing();
function assertNoMissing(){if(W.size)throw Error('fixture scope not fully read');}
console.log(JSON.stringify({counts:C,rows:out.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.at-b.at)}));
