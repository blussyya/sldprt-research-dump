'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scripts,names,planes]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native');
const {delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const wanted=new Map(JSON.parse(fs.readFileSync(names)).map(r=>[r.file,r]));
const known=new Map(JSON.parse(fs.readFileSync(planes)).map(r=>[r.file,r]));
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
   labels.get(key).push([w[1],w[2]>>>0,w[4]]);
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
 const has=(f,v)=>meta.labels.get(body+':'+f)?.some(x=>x.every((n,j)=>n===v[j]))??false;
 const at=(j,v)=>[...(ends.get(j)??[])].some(f=>has(f,v));
 return {eligible,has,at};
}
function choose(Q,A,body,E){
 const {eligible,has,at}=candidates(A,E,body),result=[];
 for(const r of Q.rows){
  const V=r.roleNames.map(x=>x.slice(1));
  const pair=W=>eligible.filter(e=>has(e.plus,W[0])&&has(e.minus,W[1]));
  const ordered=(edges,W)=>edges.filter(e=>at(e.ends[0],W[2])&&at(e.ends[1],W[3]));
  const first=pair(V),matches=ordered(first,V);
  const flipped=ordered(pair([V[1],V[0],V[2],V[3]]),V);
  const rev=ordered(first,[V[0],V[1],V[3],V[2]]);
  const biased=V.map(([a,b,c])=>[a,b,c+1]);
  const biasedPair=pair(biased),shift=ordered(biasedPair,biased);
  result.push({at:r.at,finPair:first.map(e=>e.id),
               complete:matches.map(e=>({edge:e.id,curve:e.curve,walls:e.walls,fin:[e.plus,e.minus]})),
               swappedFins:flipped.map(e=>e.id),swappedEndpoints:rev.map(e=>e.id),
               shiftedKeys:shift.map(e=>e.id),shiftFirstTwo:biasedPair.map(e=>e.id)});
 }
 return result;
}
const output=[];
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const b=fs.readFileSync(p.join(root,rel)),h=createHash('sha256').update(b).digest('hex'),Q=wanted.get(h);
 if(!Q)continue;
 wanted.delete(h);
 const G=known.get(h),[w]=G.checks;
 if(G.checks.length!==1)throw Error('no unique comparison state');
 const I=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),S=P.streams(b,codec);
 const stem=I.streams.find(s=>s.id===Q.stream).name;
 const raw=S[stem.replace(/-ResolvedFeatures$/,'-Partition')]??S[stem.replace(/Config-0-ResolvedFeatures$/,'Partition')];
 const sections=P.sections(raw,0,codec).out,j=w.base[0],entry=sections[j],bytes=Buffer.from(entry.body);
 const parsed=XT.parse(bytes,true),meta=attributes(parsed.nodes);
 const [[current]]= [...meta.last].filter(([,q])=>q===Q.owner),atom=meta.atom.get(current);
 if(atom===undefined||parsed.error)throw Error('unreadable primary atom scope');
 let checks;
 const st=delta(Buffer.from(sections[j+1].body),{bytes,parsed},XT,(g,live)=>{
  if(g.id!==w.before[1])return;
  if(g.prev!==0||g.header[4]!==0)throw Error('comparison is not first primary undo');
  const A={...parsed,nodes:[...live.values()]},E=attributes(A.nodes);
  const [[body]]= [...E.atom].filter(([id,v])=>v===atom&&E.last.get(id)===w.beforeOwner);
  checks=choose(Q,A,body,E);
 });
 if(st.error||Object.keys(st.mismatch??{}).length||!checks)throw Error('comparison replay failed');
 const after=new Map(w.proof.flatMap(x=>x.matches.map(m=>[m.edge,x.face])));
 for(const r of checks)r.comparableBevels=r.complete.flatMap(e=>after.has(e.edge)?[after.get(e.edge)]:[]);
 output.push({file:h,stream:Q.stream,code:Q.code,owner:Q.owner,count:Q.count,countAt:Q.countAt,
              moreSentinels:Q.moreSentinels,earlier:w.before,bodyAtom:atom,checks});
}
if(wanted.size)throw Error('fixture missing');
console.log(JSON.stringify(output.sort((a,b)=>a.file.localeCompare(b.file)),null,1));
