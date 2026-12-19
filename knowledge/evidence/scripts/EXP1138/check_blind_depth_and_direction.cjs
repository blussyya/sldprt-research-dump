'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scripts,report]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt'),G=require(reader+'/src/geom/eval');
const {delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const T=1e-9,A=1e-10,codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const source=JSON.parse(fs.readFileSync(report)),wanted=new Map(),output=[];
for(const r of source.rows){
 if(!wanted.has(r.file))wanted.set(r.file,[]);
 wanted.get(r.file).push({...r,attempts:0,observed:[],owners:new Set()});
}
function verify(nodes,Q,stage){
 const N=new Map(nodes.map(n=>[n.index,n])),last=new Map(),bodyFaces=new Map();
 for(const n of N.values()){
  if(n.type===81&&N.get(N.get(n.values.definition)?.values.identifier)?.values.string==='LAST_BODY_MODIFYING_FEATURE_ID'){
   const values=n.values.fields.flatMap(j=>N.get(j)?.type===82?Array.from(N.get(j).values.values):[]);
   if(values.length===1)last.set(n.values.owner,values[0]);
  }
  if(n.type!==14)continue;
  const body=N.get(n.values.shell||n.values.front_shell)?.values.body;
  if(!body)continue;
  if(!bodyFaces.has(body))bodyFaces.set(body,[]);
  bodyFaces.get(body).push(n);
 }
 for(const r of Q){
  const U=G.unit(r.normal),loc=x=>G.dot(U,G.sub(x,r.origin)); r.attempts++;
  for(const [body,faces]of bodyFaces){
   if(last.get(body)!==r.owner)continue;
   r.owners.add(body);
   if(faces.length<3)continue;
   const byHeight=[],uniqueVertices=new Map();let unchecked=false;
   for(const f of faces){
    const s=N.get(f.values.surface);
    if(s?.name==='PLANE'){
     const aim=Math.abs(G.dot(U,G.unit(s.values.normal)));
     if(aim>=1-A)byHeight.push({height:loc(s.values.pvec),face:f.values.node_id??f.index});
     else if(aim>A){unchecked=true;break;}
    }else if(!['CYLINDER','CONE'].includes(s?.name)||Math.abs(1-Math.abs(G.dot(G.unit(s.values.axis),U)))>A){
     unchecked=true;break;
    }
    const seenL=new Set();
    for(let l=f.values.loop;l;){
     const L=N.get(l);
     if(!L||seenL.has(l)){unchecked=true;break;}
     seenL.add(l);
     const first=L.values.fin,seenF=new Set();
     for(let q=first;q;){
      const fin=N.get(q),v=N.get(fin?.values.vertex),x=N.get(v?.values.point)?.values.pvec;
      if(seenF.has(q)){unchecked=true;break;}
      seenF.add(q);
      if(x)uniqueVertices.set(v.index,loc(x));
      else if(fin?.values.vertex){unchecked=true;break;}
      q=fin?.values.forward;
      if(q===first)break;
     }
     l=L.values.next;
    }
   }
   if(unchecked||!uniqueVertices.size||byHeight.length<2)continue;
   const distinct=[];
   for(const a of byHeight.sort((a,b)=>a.height-b.height))
    if(!distinct.length||a.height-distinct.at(-1)>T)distinct.push(a.height);
   if(distinct.length!==2||[...uniqueVertices.values()].some(x=>!distinct.some(y=>Math.abs(x-y)<=T)))continue;
   const [lo,hi]=distinct;
   if(hi-lo<=T)continue;
   const reverse=Math.abs(lo)<=T?0:Math.abs(hi)<=T?1:null;
   if(reverse===null)continue;
   r.observed.push({stage,body,faces:faces.length,vertices:uniqueVertices.size,reverse,
                    capAt:byHeight.map(v=>v.face),spanMetres:hi-lo,
                    shifts:r.values.filter(q=>Math.abs(q[2]-(hi-lo))<=T).map(q=>q[0])});
  }
 }
}
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const b=fs.readFileSync(p.join(root,rel)),file=createHash('sha256').update(b).digest('hex'),Q=wanted.get(file);
 if(!Q)continue;
 wanted.delete(file);
 const M=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,file+'.json.gz'))));
 const S=P.streams(b,codec);
 for(const i of new Set(Q.map(r=>r.stream))){
  const L=Q.filter(r=>r.stream===i),name=M.streams.find(s=>s.id===i).name;
  const N=S[name.replace(/-ResolvedFeatures$/,'-Partition')]??S[name.replace(/Config-0-ResolvedFeatures$/,'Partition')];
  if(!N)continue;
  const sections=P.sections(N,0,codec).out;
  for(const [j,q]of sections.entries()){
   if(q.kind!=='partition')continue;
   const bytes=Buffer.from(q.body),parsed=XT.parse(bytes,true);
   if(parsed.error)continue;
   verify(parsed.nodes,L,[j,null]);
   if(sections[j+1]?.kind==='deltas')delta(Buffer.from(sections[j+1].body),{bytes,parsed},XT,(g,live)=>verify([...live.values()],L,[j,g.id]));
  }
 }
 for(const {origin,normal,owners,observed,values,...r}of Q){
  const known=new Set();
  const unique=observed.filter(v=>{
   const k=JSON.stringify([v.body,v.faces,v.capAt,v.reverse,v.spanMetres,v.shifts]);if(known.has(k))return false;
   known.add(k);return true;
  });
  output.push({...r,possibleOffsets:values.map(x=>x[0]),ownedBodies:owners.size,observed:unique});
 }
}
if(wanted.size)throw Error('fixture missing');
console.log(JSON.stringify({counts:source.counts,rows:output.sort((a,b)=>a.file.localeCompare(b.file))},null,1));
