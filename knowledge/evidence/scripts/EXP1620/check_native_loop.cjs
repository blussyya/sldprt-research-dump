'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,S,ROOT,SC]=process.argv.slice(2).map(x=>p.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern');
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const B=require(R+'/src/brep/native');
const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
const W=new Map(),rows=[],tol=1e-9;
for(const q of JSON.parse(fs.readFileSync(SC)).rows){
 if(!W.has(q.file))W.set(q.file,[]);
 W.get(q.file).push(q);
}
const sha=b=>createHash('sha256').update(b).digest('hex');
const txt=v=>Array.isArray(v)?v.join(''):v;
function view(nodes){
 const N=new Map(nodes.map(n=>[n.index,n])), named=new Map(),faces=new Map(),loops=[];
 for(const attr of nodes){
  if(attr.type!==81)continue;
  const def=txt(N.get(N.get(attr.values.definition)?.values.identifier)?.values.string);
  if(!['EDGE_ID_2001','FACE_ID_2001'].includes(def))continue;
  const edge=N.get(attr.values.owner);
  const w=Array.from(N.get(attr.values.fields?.[2])?.values?.values??[]);
  if(edge?.name!==(def==='EDGE_ID_2001'?'EDGE':'FACE')||w.length<5)continue;
  const list=def==='EDGE_ID_2001'?named:faces;
  if(!list.has(edge.index))list.set(edge.index,[]);
  list.get(edge.index).push(w);
 }
 for(const loop of nodes){
  if(loop.name!=='LOOP')continue;
  const f=N.get(loop.values.face),shell=N.get(f?.values.shell)??N.get(f?.values.front_shell);
  if(f?.name!=='FACE'||shell?.name!=='SHELL'||N.get(shell.values.body)?.name!=='BODY')continue;
  const fin=loop.values.fin,out=[],seen=new Set();
  for(let k=fin;k;){
   const t=N.get(k),e=N.get(t?.values.edge);
   if(!t||seen.has(k)||t.values.loop!==loop.index||e?.name!=='EDGE')break;
   const other=N.get(t.values.other);
   const opposite=N.get(N.get(other?.values.loop)?.values.face);
   const otherShell=N.get(opposite?.values.shell)??N.get(opposite?.values.front_shell);
   const reciprocal=other?.name==='FIN'&&other.values.other===t.index&&other.values.edge===e.index
      &&other.values.sense!==t.values.sense&&opposite?.name==='FACE'&&otherShell?.values.body===shell.values.body;
   seen.add(k);out.push({edge:e.index,opposite:reciprocal?opposite.index:null});
   k=t.values.forward;
   if(k===fin){loops.push({loop:loop.index,face:f.index,body:shell.values.body,edges:out});break;}
  }
 }
 return {named,faces,loops};
}
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(ROOT,f)),h=sha(raw);
 if(!W.has(h))continue;
 const pending=W.get(h),A=L.archive(raw);W.delete(h);
 const compared=new Set();
 const directory=A.ole?O.read(raw).entries.filter(x=>x.type===2):Z.readDirectory(raw);
 const index=new Map(directory.map((entry,i)=>[entry.name,i]));
 for(const [n,E]of A.by){
  const match=/^(?:Contents\/)?Config-(\d+)-ResolvedFeatures$/i.exec(n);
  if(!match)continue;
  const b=A.ole?Buffer.from(O.read(raw).stream(E)):z.inflateRawSync(raw.subarray(E.dataStart,E.dataStart+E.compSize),{maxOutputLength:E.size});
  if(!A.ole){assert.equal(b.length,E.size);assert.equal(Z.crc32(b),E.crc);}
  const hash=sha(b),cfg=Number(match[1]),batch=pending.filter(q=>q.rfSHA256===hash&&q.stream===index.get(n));
  if(!batch.length)continue;
  for(const q of batch){assert(!compared.has(q));compared.add(q);}
  const sec=A.exact('Config-'+cfg+'-Partition')??(cfg===0?A.exact('Partition'):null);
  if(!sec){for(const q of batch)rows.push({...q,config:cfg,reason:'missing partition'});continue;}
  const r=P.sections(A.read(sec),0,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync});
  if(r.error){for(const q of batch)rows.push({...q,config:cfg,reason:'partition sections refused'});continue;}
  const all=[],fail=[];
  for(const [i,s] of r.out.entries()){
   if(s.kind!=='partition')continue;
   const bytes=Buffer.from(s.body),base=X.parse(bytes,true);
   if(base.error||!base.terminated||base.consumed!==base.total){fail.push([i,'parse']);continue;}
   const temporary=[['base',base.nodes]];
   if(r.out[i+1]?.kind==='deltas'){
    const D=delta(Buffer.from(r.out[i+1].body),{bytes,parsed:base},X,(g,N)=>temporary.push([g.id,[...N.values()]]));
    if(D.error||Object.keys(D.mismatch??{}).length){fail.push([i,'replay']);continue;}
   }
   for(const [j,nodes]of temporary){
    const lines=view(nodes,base);
    if(lines)all.push([i,j,lines]);else fail.push([i,j,'topology']);
   }
  }
  for(const q of batch){
   const probes=[-4,-2,0,2,4].map(d=>q.keys.map(([x])=>[b.readUInt32LE(x+8+d),b.readUInt32LE(x+12+d),b.readUInt32LE(x+16+d)]));
   const results=probes.map((K,shift)=>{
    const exact=(w,k)=>w[1]===k[0]&&(w[2]>>>0)===k[1]&&w.length===5&&w[4]===k[2];
    const prefix=(w,k)=>w[1]===k[0]&&(w[2]>>>0)===k[1]&&w[4]===k[2];
    const report=[];
    for(const [section,state,{named,faces,loops}]of all){
     const hit=K.map(k=>[...named].filter(([,W])=>W.some(w=>exact(w,k))).map(([i])=>i));
     const relaxed=K.map(k=>[...named].filter(([,W])=>W.some(w=>prefix(w,k))).map(([i])=>i));
     const full=[];
     for(const l of loops){
      if(l.edges.length!==K.length||!K.every(k=>l.edges.some(e=>(faces.get(e.opposite)??[]).some(w=>prefix(w,k)))))continue;
      const direction=[];
      for(const dir of [-1,1])for(let off=0;off<K.length;off++){
       if(K.every((k,i)=>(faces.get(l.edges[(off+i*dir+K.length)%K.length].opposite)??[]).some(w=>prefix(w,k))))direction.push([dir,off]);
      }
      full.push([l.loop,l.face,l.body,direction]);
     }
     const matchedFaces=K.map((k,i)=>[...faces].flatMap(([id,W])=>W.filter(w=>prefix(w,k)).map(w=>{
      const at=q.keys[i][0];
      return [id,w[0],w[3],w.length,w[5]===b.readInt32LE(at+20),w[6]===b.readInt32LE(at+24)];
     })));
     const counts={};
     for(const [kind,names] of [['edge',named],['face',faces]]){
      const W=[...names.values()].flat();
      const by=(k,cb)=>W.some(w=>cb(w,k));
      counts[kind]=[K.filter(k=>by(k,(w,k)=>w[1]===k[0])).length,
       K.filter(k=>by(k,(w,k)=>w[1]===k[0]&&(w[2]>>>0)===k[1])).length,
       K.filter(k=>by(k,prefix)).length];
     }
     report.push({section,state,hit,relaxed,full,counts,matchedFaces});
    }
    return report;
   });
   rows.push({...q,config:cfg,states:all.length,fail,results});

  }
 }
 for(const q of pending)if(!compared.has(q))rows.push({...q,reason:'exact RF archive not found'});
}
assert.equal(W.size,0);
console.log(JSON.stringify(rows.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.wrapper-b.wrapper)));
