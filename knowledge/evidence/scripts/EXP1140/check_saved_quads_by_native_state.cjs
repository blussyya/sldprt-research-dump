'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scripts,nativeEvidence,savedEvidence]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt'),G=require(reader+'/src/geom/eval');
const {delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const Display=require(reader+'/src/display');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},T=1e-9;
const P0=JSON.parse(fs.readFileSync(nativeEvidence)),D0=JSON.parse(fs.readFileSync(savedEvidence));
const missed=new Set(D0.rows.filter(r=>r.comparisons.tested.some(q=>q.exact.length===0)).map(r=>r.file));
const W=new Map(P0.rows.filter(r=>missed.has(r.file)).map(r=>[r.file,r]));
const sha=x=>createHash('sha256').update(x).digest('hex');
const point=x=>x.map(v=>Math.fround(v)||0).join(':');
const points=x=>[...new Set(x.map(point))].sort().join('|');
const bit=new DataView(new ArrayBuffer(4));
const f32=x=>{bit.setFloat32(0,x,true);return bit.getUint32(0,true)};
const same=(a,b)=>a.every((x,i)=>x.every((v,j)=>f32(v)===f32(b[i][j])));
function readLoop(N,F){
 const l=N.get(F.values.loop);
 if(!l||l.values.next)return null;
 const f=l.values.fin,q=[],seen=new Set();let j=f;
 while(j&&!seen.has(j)&&q.length<4){
  seen.add(j);
  const fin=N.get(j),edge=N.get(fin?.values.edge),cur=N.get(edge?.values.curve);
  const x=N.get(N.get(N.get(fin?.values.other)?.values.vertex)?.values.point)?.values.pvec;
  const y=N.get(N.get(fin?.values.vertex)?.values.point)?.values.pvec;
  if(cur?.name!=='LINE'||!x||!y)return null;
  q.push([x,y]);j=fin.values.forward;
 }
 if(q.length!==4||j!==f||q.some((v,i)=>G.dist(v[1],q[(i+1)%4][0])>T))return null;
 const v=q.map(x=>x[0]);
 if(new Set(v.map(point)).size!==4)return null;
 return v;
}
function describe(nodes,hidden){
 const N=new Map(nodes.map(n=>[n.index,n])),quads=new Map(),last=new Map(),owners=new Set(),nativeFaces=[];
 for(const n of N.values()){
  if(n.type===81&&N.get(N.get(n.values.definition)?.values.identifier)?.values.string==='LAST_BODY_MODIFYING_FEATURE_ID'){
   const v=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
   if(v.length===1)last.set(n.values.owner,v[0]);
  }
 }
 for(const n of N.values()){
  if(n.type!==14)continue;
  const body=N.get(n.values.shell||n.values.front_shell)?.values.body;
  if(hidden.has(body))continue;
  const id=n.values.node_id??n.index,owner=last.get(body)??null;
  if(owner!==null)owners.add(owner);
  nativeFaces.push(id);
  if(N.get(n.values.surface)?.name!=='PLANE')continue;
  const v=readLoop(N,n);
  if(!v)continue;
  const key=points(v);
  if(!quads.has(key))quads.set(key,[]);
  quads.get(key).push({native:id,owner,body,V:[2,3,1,1,3,0].map(i=>v[i])});
 }
 return {quads,owners:[...owners].sort((a,b)=>a-b),nativeFaces};
}
function evaluate(nodes,saved,scope,hidden=new Set()){
 const {quads,owners,nativeFaces}=describe(nodes,hidden);
 const rows=[];
 for(const r of saved){
  const M=quads.get(r.key)??[];
  const hits=M.map(x=>({native:x.native,owner:x.owner,body:x.body,exact:same(x.V,r.V)}));
  if(hits.length)rows.push({face:r.face,raw:r.raw,hits});
 }
 const touches=rows.filter(x=>x.hits.length===1);
 return {...scope,nativeFaces:nativeFaces.length,quadSets:quads.size,owners,matched:rows.length,
         unique:touches.length,exact:touches.filter(v=>v.hits[0].exact).length,
         rows:touches};
}
const results=[];
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const b=fs.readFileSync(p.join(root,rel)),key=sha(b),w=W.get(key);
 if(!w)continue;
 W.delete(key);
 const M=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,key+'.json.gz'))));
 const S=Object.fromEntries(Object.entries(P.streams(b,codec)).filter(([k])=>
  !/(DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
 const stem=M.streams.find(s=>s.id===w.stream).name;
 const name=[stem.replace(/-ResolvedFeatures$/,'-Partition'),stem.replace(/Config-0-ResolvedFeatures$/,'Partition')]
            .find(n=>S[n]);
 if(!name)throw Error('missing native stream in cap-checked file');
 const display=Display.parseSLDPRT(b,codec.inflateRaw,codec.inflate);
 const saved=[];
 for(const [face,x]of display.faces.entries()){
  if(x.triangleIndices.length!==6)continue;
  const V=[...x.triangleIndices].map(i=>Array.from(x.vertices.slice(3*i,3*i+3)));
  if(new Set(V.map(point)).size!==4)continue;
  saved.push({face,raw:x.metadata?.rawId??null,V,key:points(V)});
 }
 const sections=P.sections(S[name],0,codec).out,rows=[],stages=[];
 for(const [j,s]of sections.entries()){
  if(s.kind!=='partition')continue;
  const bytes=Buffer.from(s.body),parsed=XT.parse(bytes,true);
  if(parsed.error)continue;
  rows.push(evaluate(parsed.nodes,saved,{stage:[j,null]}));
  if(sections[j+1]?.kind!=='deltas')continue;
  const st=delta(Buffer.from(sections[j+1].body),{bytes,parsed},XT,(g,live)=>{
   rows.push(evaluate([...live.values()],saved,{stage:[j,g.id],prev:g.prev,to:g.to,fork:!!g.header[4]}));
  });
  stages.push([j,st.error??null]);
 }
 let assembled;
 try{
  const m=P.assemble(S,name,codec,{});
  const hidden=new Set(m.parsed.hidden??[]);
  assembled=evaluate(m.parsed.nodes,saved,{stage:'assembled',kind:m.kind,hiddenCount:hidden.size},hidden);
 }
 catch(e){assembled={status:e.constructor.name};}
 const stock=rows.find(r=>String(r.stage)===String(w.stage));
 if(!stock)throw Error('stock state missing');
 results.push({file:key,stream:w.stream,code:w.code,sourceOwner:w.owner,sourceStage:w.stage,reversed:w.reversed,
               eligible:saved.length,stock,assembled,stages,displayErrorCount:display.errors.length,
               states:rows.map(({rows,...q})=>q)});
}
if(W.size)throw Error('fixture missing');
console.log(JSON.stringify(results.sort((a,b)=>a.file.localeCompare(b.file)),null,1));
