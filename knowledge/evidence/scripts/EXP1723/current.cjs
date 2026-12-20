const prior=JSON.parse(fs.readFileSync(process.env.E1720));
const archive=JSON.parse(fs.readFileSync(process.env.ARCHIVE));
const files=new Map();
for(const e of prior.rows){
 const [h,stream,frame,curve]=e.key;
 const f=archive.find(f=>f.h===h&&f.stream===stream&&f.frame===frame&&f.expandedDigest===e.frameDigest);
 const p=f?.C.find(c=>c.index===curve)?.literal;
 assert(p);
 if(!files.has(h))files.set(h,[]);
 files.get(h).push({key:e.key,config:f.config,digest:p});
}
const captured=new WeakMap();
const parse=X.parse;
X.parse=function(bytes,...args){const g=parse(bytes,...args);captured.set(g,bytes);return g;};
const report=[];
for(const name of fs.readdirSync(ORI,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(path.join(ORI,name)),h=hash(raw),targets=files.get(h);
 if(!targets)continue;
 files.delete(h);
 const q=proof.get(h);
 assert(q?.sel.selected!=null);
 const orig=L.archive(raw);
 const safe=/^(?:Contents\/)?(?:Partition|Config-\d+-(?:Partition|FeatureBodies\/LocalBodies))$/i;
 const a={...orig,names:orig.names.filter(n=>safe.test(n)),read(n){assert(safe.test(n));return orig.read(n);}};
 const r=L.sourceRows(a,{ids:[q.sel.selected]},false).get(q.sel.selected);
 const b=L.graphSections(r,'native');
 assert(b&&b.M.faces.length===q.native.faces);
 const chosen=[...r.primary.slice(0,1).map(x=>['primary',x]),...r.local.map(x=>['local',x])].filter(([,x])=>x.parsed);
 let offset=0;
 const nd=new Map(b.parsed.nodes.map(n=>[n.index,n]));
 const hidden=new Set(b.parsed.hidden??[]);
 const candidates=[],sameWord=[];
 const gates={}; const count=k=>{gates[k]=(gates[k]??0)+1;};
 for(const [kind,src] of chosen){
   const g=src.parsed,bytes=captured.get(g);
   assert(bytes&&g.terminated&&!g.error&&g.consumed===g.total);
   const originDigest=hash(bytes);
   for(const n of g.nodes){
     if(n.name!=='INTERSECTION')continue;
     count('all source INTERSECTION');
     const ni=n.index+offset,cn=nd.get(ni);
     assert(cn?.name===n.name);
     const e=nd.get(cn.values.owner);
     const p=literalSignatures(g,bytes,n);
     const ownBody=e?.name==='EDGE'?nd.get(e.values.owner):null;
     const status={kind,originDigest,rawCurve:n.index,selectedCurve:ni,digest:p,
                   body:ownBody?.name==='BODY'?ownBody.index:null,gate:null};
     if(p) sameWord.push(status);
     const stop=why=>{status.gate=why;};
     if(e?.name!=='EDGE'||e.values.curve!==ni){stop('no direct primary EDGE owner');continue;}
     if(hidden.has(e.values.owner)){stop('hidden BODY');continue;}
     count('primary EDGE, visible body');
     const body=nd.get(e.values.owner),a=nd.get(e.values.fin),b=nd.get(a?.values.other);
     if(body?.name!=='BODY'||a?.name!=='FIN'||b?.name!=='FIN'||b.values.other!==a.index||
        a.values.edge!==e.index||b.values.edge!==e.index||a.values.curve||b.values.curve){stop('FIN relation or alternate carrier');continue;}
     count('reciprocal FINs, no alternate carrier');
     const faces=[a,b].map(f=>nd.get(nd.get(f.values.loop)?.values.face));
     if(faces.some(f=>f?.name!=='FACE'||nd.get(f.values.shell)?.values.body!==body.index)||faces[0]===faces[1]){stop('face ownership');continue;}
     if(faces.map(f=>f.values.surface).sort((a,b)=>a-b).join() !== cn.values.surface.slice().sort((a,b)=>a-b).join()){stop('face support pointers');continue;}
     count('owned faces with the same supports');
     if(!p)continue;
     stop('joins guarded current geometry');
     const member=src.rows.find(x=>x.ptr+offset===body.index);
     assert(member&&member.member!==0);
     candidates.push({kind,originDigest,rawCurve:n.index,selectedCurve:ni,selectedEdge:e.index,selectedBody:body.index,
                      member:member.member,digest:p});
   }
   offset+=g.nodes.reduce((m,n)=>Math.max(m,n.index),0);
 }
 report.push({h,selectedConfig:q.sel.selected,selectedSourceCount:chosen.length,
              selectedGuardedCandidates:candidates.length,gates,
              rows:targets.map(t=>{const joins=candidates.filter(c=>c.digest.geometry===t.digest.geometry);
               return {key:t.key,archiveConfig:t.config,archiveDigest:t.digest,
                allExactWordCandidates:sameWord.filter(c=>c.digest.geometry===t.digest.geometry).map(({digest,...c})=>c),
                sameFileSelectedMatches:joins,sameConfigSelectedMatches:joins.filter(()=>t.config===q.sel.selected).length,
                strictPartialCounts:Object.fromEntries(['curve','chart','limits','supports'].map(k=>[k,candidates.filter(c=>c.digest[k]===t.digest[k]).length]))};
              })});
}
assert(!files.size);
console.log(JSON.stringify(report.sort((a,b)=>a.h.localeCompare(b.h))));
