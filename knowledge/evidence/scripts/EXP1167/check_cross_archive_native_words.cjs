'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scripts,report]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const widths={moFromSktEnt3IntSurfIdRep_c:3,moEndFace3IntSurfIdRep_c:3,moEndFaceSurfIdRep_c:2,
 moFromSktEntSurfIdRep_c:1,moSimpleSurfIdRep_c:1,moFilletSurfIdRep_c:1};
const source=JSON.parse(fs.readFileSync(report)),W=new Map(),out=[];
for(const q of source.rows){
 const width=q.className==='untypedShortTopologyName'?1:widths[q.className];
 if(!width||q.outsideEnds-q.keyAt!==4)continue;
 if(!W.has(q.file))W.set(q.file,[]);
 W.get(q.file).push({...q,width,states:0,owned:0,byShift:q.words.map(()=>new Map())});
}
function labels(nodes){
 const N=new Map(nodes.map(n=>[n.index,n])),O=new Map();
 for(const n of nodes){
  if(n.type!==81||N.get(N.get(n.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;
  const f=N.get(n.values.owner),w=N.get(n.values.fields[2])?.values?.values;
  if(f?.type!==14||!w||w.length!==5)continue;
  const key=w[1]+':'+(w[2]>>>0),body=N.get(f.values.shell||f.values.front_shell)?.values.body;
  if(!O.has(key))O.set(key,[]);
  O.get(key).push({id:f.values.node_id??f.index,body,type:w[0],words:Array.from(w).slice(4,7)});
 }
 return O;
}
function compare(nodes,Q,stage){
 const L=labels(nodes);
 for(const r of Q){
  r.states++;
  const V=L.get(r.owner+':'+r.stamp)??[];
  if(!V.length)continue;
  r.owned++;
  for(const [j,value]of r.words.entries()){
   const same=V.filter(w=>w.words.length>=r.width&&value.slice(0,r.width).every((x,i)=>x===w.words[i]));
   const g=r.byShift[j];
   for(const w of same){
    const k=[stage[0],w.type,w.id,w.body].join(':');
    if(!g.has(k))g.set(k,{nativePartition:stage[0],nativeType:w.type,nativeFace:w.id,nativeBody:w.body,firstWitness:stage.slice(1),states:0,observedTuples:new Set()});
    const q=g.get(k);q.states++;q.observedTuples.add(w.words.join(':'));
   }
  }
 }
}
const select=(q)=>{
 const {byShift,words,...r}=q;
 r.words=words.map(v=>v.slice(0,r.width));
 r.tests=byShift.map(e=>[...e.values()].map(({observedTuples,...u})=>({...u,observedTuples:[...observedTuples].sort()})));
 return r;
};
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const b=fs.readFileSync(p.join(root,rel)),h=createHash('sha256').update(b).digest('hex'),Q=W.get(h);
 if(!Q)continue;
 W.delete(h);
 const M=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),Ss=P.streams(b,codec);
 const r=Q;
 for(const [stem,raw] of Object.entries(Ss)){
  if(!/(?:^|\/)(?:Config-\d+-)?Partition$/i.test(stem))continue;
  const id=M.streams.find(s=>s.name===stem)?.id;
  if(id==null)continue;
  const sections=P.sections(raw,0,codec).out;
  for(const [j,v]of sections.entries()){
   if(v.kind!=='partition')continue;
   const B=Buffer.from(v.body),parsed=XT.parse(B,true);
   if(parsed.error)continue;
   compare(parsed.nodes,r,[id,j,null]);
   if(sections[j+1]?.kind==='deltas'){
    const trial=r.map(x=>({...x,states:0,owned:0,byShift:x.words.map(()=>new Map())}));
    const replay=delta(Buffer.from(sections[j+1].body),{bytes:B,parsed},XT,(g,live)=>compare([...live.values()],trial,[id,j,g.id]));
    if(replay.error||Object.keys(replay.mismatch??{}).length)continue;
    for(const [i,x]of trial.entries()){
     r[i].states+=x.states;r[i].owned+=x.owned;
     for(const [j,m]of x.byShift.entries())for(const [key,hit]of m){
      const before=r[i].byShift[j].get(key);
      if(!before){r[i].byShift[j].set(key,hit);continue;}
      before.states+=hit.states;
      for(const v of hit.observedTuples)before.observedTuples.add(v);
     }
    }
   }
  }
 }
 out.push(...Q.map(select));
}
if(W.size)throw Error('fixture missing');
console.log(JSON.stringify({widths,shifts:[-4,-2,0,2,4],rows:out.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.at-b.at)},null,1));
