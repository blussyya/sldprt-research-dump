'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scripts,names]=process.argv.slice(2,7).map(x=>p.resolve(x));
const wide=true;
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native');
const {delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const wanted=new Map();
for(const r of JSON.parse(fs.readFileSync(names)).rows){
 if(!wanted.has(r.file))wanted.set(r.file,[]);
 wanted.get(r.file).push({...r,witnesses:[],sections:[],noPreviousAtom:0});
}
const fins=f=>f.loops.flatMap(l=>l.coedges);
const curve=e=>e?.type==='trimmed'?curve(e.basis):e;
function attributes(nodes){
 const N=new Map(nodes.map(x=>[x.index,x])),atom=new Map(),last=new Map(),labels=new Map();
 for(const n of N.values()){
  if(n.type!==81)continue;
  const k=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  if(k==='FACE_ID_2001'){
   const f=N.get(n.values.owner),w=N.get(n.values.fields[2])?.values?.values;
   if(f?.type!==14||w?.length<5)continue;
   const shell=N.get(f.values.shell||f.values.front_shell);
   if(!shell?.values?.body)continue;
   const name=f.values.node_id??f.index,key=shell.values.body+':'+name;
   if(!labels.has(key))labels.set(key,[]);
   labels.get(key).push(wide?[w[1],w[2]>>>0,w[4],w[5],w[6],w[0]]:[w[1],w[2]>>>0,w[4]]);
  }else if(k==='ATOM_ID_2001'||k==='LAST_BODY_MODIFYING_FEATURE_ID'){
   const v=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
   if(v.length===1)(k==='ATOM_ID_2001'?atom:last).set(n.values.owner,v[0]);
  }
 }
 return {atom,last,labels};
}
function candidates(model,meta,body){
 const M=build(model),edges=new Map(),ends=new Map();
 for(const f of M.faces.filter(q=>q.body===body))for(const c of fins(f)){
  if(!edges.has(c.edge))edges.set(c.edge,[]);
  edges.get(c.edge).push([f.id,c.sense,f.surface.type]);
  for(const x of (M.edges.get(c.edge)?.v??[]).filter(Boolean)){
   if(!ends.has(x))ends.set(x,new Set());
   ends.get(x).add(f.id);
  }
 }
 const eligible=[];
 for(const [id,faces]of edges){
  const e=M.edges.get(id);
  if(faces.length!==2||e?.v?.length!==2||!e.v.every(Boolean))continue;
  const p=faces.find(x=>x[1]===true),n=faces.find(x=>x[1]===false);
  if(p&&n)eligible.push({id,plus:p[0],minus:n[0],walls:[p[2],n[2]],ends:e.v,curve:curve(e.curve)?.type});
 }
 const words=(f,v)=>(meta.labels.get(body+':'+f)??[]).filter(x=>v.every((n,j)=>n===x[j]));
 const has=(f,v)=>words(f,v).length>0;
 const at=(j,v)=>[...(ends.get(j)??[])].some(f=>has(f,v));
 const atWords=(j,v)=>[...(ends.get(j)??[])].flatMap(f=>words(f,v));
 return {eligible,has,at,words,atWords};
}
function choose(Q,A,body,E){
 const {eligible,has,at,words,atWords}=candidates(A,E,body),result=[];
 for(const r of Q.rows){
  const V=r.roleNames.map(x=>x.slice(1));
  const pair=W=>eligible.filter(e=>has(e.plus,W[0])&&has(e.minus,W[1]));
  const ordered=(edges,W)=>edges.filter(e=>at(e.ends[0],W[2])&&at(e.ends[1],W[3]));
  const first=pair(V),matches=ordered(first,V);
  const flipped=ordered(pair([V[1],V[0],V[2],V[3]]),V);
  const rev=ordered(first,[V[0],V[1],V[3],V[2]]);
  const biased=V.map(([a,b,c])=>[a,b,c+1]);
  const biasedPair=pair(biased),shift=ordered(biasedPair,biased);
  const suffix=[];
  if(wide&&matches.length===1){
   const [e]=matches;
   for(const t of r.extra){
    const j=t.j,v=V[j];
    const labels=(j===0?words(e.plus,v):j===1?words(e.minus,v):atWords(e.ends[j-2],v));
    const expected={40:1,47:1,74:0,81:2,83:2};
    const pairs=[...new Map(labels.filter(q=>{
     const n=expected[q[5]];
     return n!==undefined&&q.slice(3,3+n).filter(v=>v!==undefined).length===n
    }).map(q=>{
     const n=expected[q[5]],v=q.slice(3,3+n);
     return [q[5]+':'+v.join(':'),{type:q[5],v}];
    })).values()];
    const types=[...new Set(labels.map(x=>x[5]))].sort((a,b)=>a-b);
    const predicts=(p,x)=>p.v.length>0&&p.v.every((n,i)=>n===x[i]);
    const match=pairs.filter(p=>predicts(p,t.archive));
    const one=match.length===1;
    const same=x=>one&&predicts(match[0],x);
    suffix.push({at:t.at,role:j,archive:t.archive,types,choices:pairs,match,exact:same(t.archive),
      shifted:t.controls.map(same)});
   }
  }
  result.push({at:r.at,...(wide?{suffix}:{}),finPair:first.map(e=>e.id),
               complete:matches.map(e=>({edge:e.id,curve:e.curve,walls:e.walls,fin:[e.plus,e.minus]})),
               swappedFins:flipped.map(e=>e.id),swappedEndpoints:rev.map(e=>e.id),
               shiftedKeys:shift.map(e=>e.id),shiftFirstTwo:biasedPair.map(e=>e.id)});
 }
 return result;
}
const output=[];
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const b=fs.readFileSync(p.join(root,rel)),h=createHash('sha256').update(b).digest('hex'),list=wanted.get(h);
 if(!list)continue;
 wanted.delete(h);
 const I=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),S=P.streams(b,codec);
 for(const i of new Set(list.map(r=>r.stream))){
  const Q=list.filter(r=>r.stream===i),stem=I.streams.find(s=>s.id===i).name;
  const buffer=Buffer.from(S[stem]);
  if(wide)for(const q of Q)for(const r of q.rows){
   const F=r.roleNames;
   r.extra=[];
   if(r.lastFrameToNextTag!==undefined){
    const at=F[3][0],stride=r.lastFrameToNextTag;
    const n=Math.min(2,(stride-24)/4);
    const read=(d)=>Array.from({length:n},(_,k)=>buffer.readInt32LE(at+20+d+4*k));
    if(n>0)r.extra.push({at,j:3,archive:read(0),controls:[-4,-2,2,4].map(read)});
   }

  }
  const raw=S[stem.replace(/-ResolvedFeatures$/,'-Partition')]??S[stem.replace(/Config-0-ResolvedFeatures$/,'Partition')];
  if(!raw){for(const q of Q)q.sections.push('no partition');continue;}
  const sections=P.sections(raw,0,codec).out;
  for(const [j,entry]of sections.entries()){
   if(entry.kind!=='partition'||sections[j+1]?.kind!=='deltas')continue;
   const bytes=Buffer.from(entry.body),parsed=XT.parse(bytes,true);
   if(parsed.error){for(const q of Q)q.sections.push('unread partition '+j);continue;}
   const pending=new Map(),proof=[];
   const add=(V,g)=>{
    if(!g.to)return;
    const meta=attributes(V.nodes);
    if(!pending.has(g.to))pending.set(g.to,new Map());
    const L=pending.get(g.to);
    for(const q of Q)for(const [body,fid]of meta.last){
     if(fid!==q.owner)continue;
     const atom=meta.atom.get(body);if(atom===undefined)continue;
     const K=q.owner+':'+atom;
     if(!L.has(K))L.set(K,{q,atom,from:g.id});
    }
   };
   const st=delta(Buffer.from(sections[j+1].body),{bytes,parsed},XT,(g,live)=>{
    if(g.header[4]!==0)return;
    if(g.prev===0)add(parsed,{id:null,to:g.id});
    const V={...parsed,nodes:[...live.values()]},E=attributes(V.nodes);
    const now=pending.get(g.id);
    if(now)for(const [k,x]of now){
     const C=[...E.atom].filter(([body,v])=>v===x.atom&&E.last.has(body));
     if(C.length!==1){x.q.noPreviousAtom++;continue;}
     const [[body]]=C,previous=E.last.get(body);
     if(previous===x.q.owner){
      if(g.to){
       if(!pending.has(g.to))pending.set(g.to,new Map());
       pending.get(g.to).set(k,x);
      }
      continue;
     }
     const w=choose(x.q,V,body,E);
     proof.push([x.q,{atom:x.atom,earlierOwner:previous,comparing:[j,x.from,g.id],recordCount:w.length,checks:w}]);
    }
    add(V,g);
   });
   if(st.error||Object.keys(st.mismatch??{}).length){
    for(const q of Q)q.sections.push('unclosed replay '+j);
    continue;
   }
   for(const [q,v]of proof)q.witnesses.push(v);
  }
 }
 for(const {rows,...q}of list)output.push(q);
}
if(wanted.size)throw Error('fixture missing');
console.log(JSON.stringify(output.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.owner-b.owner),null,1));
