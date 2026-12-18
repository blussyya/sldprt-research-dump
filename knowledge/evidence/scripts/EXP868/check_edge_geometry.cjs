'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const {execFileSync}=require('node:child_process'),assert=require('node:assert/strict');
const P=require(p.join(reader,'src/parasolid/partition')),X=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native')),{topology}=require(p.join(reader,'src/parasolid/topology'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const G=require(p.join(reader,'src/geom/eval'));
const run=(script,input)=>execFileSync('python3',['-B',p.join(__dirname,script),root,maps],{input,maxBuffer:4e6});
const summary=run('../EXP867/read_nested_selectors.py');
const params=new Map(JSON.parse(run('read_edge_parameters.py',summary)).map(q=>[q[0]+':'+q[3],q]));
const groups=JSON.parse(run('read_edge_records.py',summary)),archive=new Map(groups.map(q=>[q.file+':'+q.start,q]));
const D=JSON.parse(summary),plan=new Map(D.rows.map(([h,c,i,r])=>[h,{c,i,r}]));
const E=f=>new Set(f.loops.flatMap(l=>l.coedges.map(c=>c.edge)));
const shared=(a,b)=>[...E(a)].filter(i=>E(b).has(i));
const output=[];
for(const dir0 of ['test files original','test files new','test files online']){
 const dir=p.join(root,dir0);
 if(!fs.existsSync(dir))continue;
 for(const file of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(file)||file.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(dir,file)),f=createHash('sha256').update(raw).digest('hex');
  const C=plan.get(f);if(!C)continue;plan.delete(f);
  const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,f+'.json.gz')))),S=P.streams(raw);
  const name=ix.streams[C.i].name.replace(/-ResolvedFeatures$/,'-Partition');
  const b=S[name],out={f,c:C.c,stream:C.i,groups:[]};
  if(!b){output.push({...out,missingNative:true});continue;}
  const parts=P.sections(b,0).out,st=new Map();
  const wants=C.r.filter(q=>q[5]!==q[8].length&&q[6]?.length===4);
  const owners=new Set(wants.map(q=>q[6][2]));
  if(!owners.size){output.push({...out,unmatchedNestedCount:C.r.map(q=>[q[0],q[5],q[8].length])});continue;}
  const relations=new Map(),scope=new Map();
  function physicalCandidate(prev,next,centre,v,edge,d,desc,angle){
   const source=prev.M.edges.get(edge),newFace=next.M.faces.find(f=>f.id===desc[0]);
   if(source.curve.type!=='circle'||source.v||!newFace)return null;
   const [plane,cyl]=[centre,v].sort((a,b)=>a.surface.type==='plane'?-1:1);
   if(plane.surface.type!=='plane'||cyl.surface.type!=='cylinder')return null;
   const wall=cyl.sameSense?-1:1,out=G.mul(plane.surface.n,plane.sameSense?-1:1);
   const r=source.curve.r,o=source.curve.c,a=newFace.surface;
   const R=[...E(newFace)].map(k=>next.M.edges.get(k));
   if(R.length!==2||R.some(e=>e.curve.type!=='circle'||e.v))return null;
   function predict(x){
    const z=a.type==='cone'?x*Math.tan(angle):x;
    const shifted=G.add(o,G.mul(out,z));
    const A=[[o,r+wall*x],[shifted,r]];
    const m=A.map(([c,r])=>R.map(e=>Math.max(G.dist(c,e.curve.c),Math.abs(r-e.curve.r))));
    return Math.min(Math.max(m[0][0],m[1][1]),Math.max(m[0][1],m[1][0]));
   }
   const trim=predict(d),wrong=predict(d+1e-6);
   const axes=Math.abs(Math.abs(G.dot(a.a,source.curve.n))-1);
   const shifted=G.add(o,G.mul(out,d));
   const centreError=a.type==='torus'?G.dist(a.c,shifted):null;
   const radiusError=a.type==='torus'?Math.max(Math.abs(a.R-(r+wall*d)),Math.abs(a.r-d)):Math.abs(a.angle-angle);
   return {edge,face:newFace.id,kind:a.type,trim,wrong,axes,centreError,radiusError,arcRadius:r};
  }
  function now(q,id,to,primary,base){
   const D=new Map(q.nodes.map(x=>[x.index,x])),own=new Map(),atoms=new Map(),tag=new Map();
   for(const n of q.nodes.filter(n=>n.type===81)){
    const k=D.get(D.get(n.values.definition)?.values?.identifier)?.values?.string;
    if(!['FACE_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID','ATOM_ID_2001'].includes(k))continue;
    const a=D.get(n.values.owner);
    if(!a)continue;
    const V=n.values.fields.flatMap(j=>{
     const w=D.get(j);
     if(w?.type!==82)return [];
     return [Array.from(w.values.values)];
    });
    if(k==='FACE_ID_2001'&&a.type===14&&V[0]?.length>=5){
     const fore=a.values.node_id;if(!tag.has(fore))tag.set(fore,[]);
     tag.get(fore).push(V[0]);
    }else if(a.type===12&&V[0]?.length===1){
     (k==='ATOM_ID_2001'?atoms:own).set(a.index,V[0][0]);
    }
   }
   const M=build(q);
   if(topology(q).errors.length)throw Error('native topology '+id);
   st.set(id,{M,own,atoms,tag,id});
   if(base){
    const k='final:'+primary;assert(!relations.has(k));relations.set(k,id);
   }
   if(to)relations.set(id,to);
   for(const [i,k] of own)if(owners.has(k)&&atoms.has(i)){
    if(!scope.has(k))scope.set(k,[]);
    scope.get(k).push([id,i,atoms.get(i)]);
   }
  }
  for(const [j,s] of parts.entries()){
   if(s.kind!=='partition')continue;
   const bytes=Buffer.from(s.body),q=X.parse(bytes,true);
   if(q.error)throw Error(q.error);
   now(q,'final:'+j,null,j,false);
   if(parts[j+1]?.kind!=='deltas')continue;
   const d=delta(Buffer.from(parts[j+1].body),{bytes,parsed:q},X,(g,live)=>
    now({...q,nodes:[...live.values()]},g.id,g.to,j,g.prev===0&&g.header[4]===0));
   if(d.error||Object.keys(d.mismatch??{}).length)throw Error(d.error??JSON.stringify(d.mismatch));
  }
  for(const [a,,head,count,t,k,u,A,names] of wants){
   const owner=u[2];
   const param=params.get(f+':'+a)?.[6]??[];
   const D1=param.find(q=>q[0]==='D1')?.[2],D2=param.find(q=>q[0]==='D2')?.[2];
   const relevant=(scope.get(owner)??[]).filter(r=>r[2]===A);
   const group={offset:a,owner,bodyAtom:A,D1,D2,scope:relevant,prior:[]};
   for(const [id,body] of relevant){
    const next=st.get(id),prev=st.get(relations.get(id));
    if(!prev)continue;
    const pbody=[...prev.atoms].filter(([,v])=>v===A);
    if(pbody.length!==1)continue;
    const pb=pbody[0][0],F=prev.M.faces.filter(f=>f.body===pb),P1=next.M.faces.filter(f=>f.body===body);
    const choices=names.map(([a,,R,C,own,stamp,key])=>F.filter(f=>prev.tag.get(f.id)?.some(q=>q[1]===own&&q[2]===stamp&&q[4]===key)));
    const combin=[];
    const sameBodyFaceID=(id)=>F.find(x=>x.id===id);
    const vtx=f=>new Set([...E(f)].flatMap(q=>prev.M.edges.get(q)?.v??[]));
    const records=archive.get(f+':'+a).records.filter(e=>e.names);
    assert.equal(choices.length,records.length*4);
    const mustPair=records.map((r,i)=>r.names.map((_,j)=>4*i+j));
    const desc=P1.filter(q=>!F.some(e=>e.id===q.id)).map(q=>[q.id,q.surface.type,q.surface.r??null,F.filter(x=>P1.some(f=>f.id===x.id&&shared(f,q).length)).map(x=>x.id)]);
    for(const [i,j,k,l] of mustPair){
     const scopes=[];
     for(const ai of choices[i])for(const aj of choices[j]){
      if(ai.id===aj.id)continue;
      for(const e of shared(ai,aj)){
       const ed=prev.M.edges.get(e),ends=ed.v;
       const fw=ends?choices[k].filter(q=>vtx(q).has(ends[0])).flatMap(q=>choices[l].filter(z=>vtx(z).has(ends[1])).map(z=>[q.id,z.id])):[];
       const rev=ends?choices[k].filter(q=>vtx(q).has(ends[1])).flatMap(q=>choices[l].filter(z=>vtx(z).has(ends[0])).map(z=>[q.id,z.id])):[];
       const incident=ends?ends.map(y=>F.filter(q=>vtx(q).has(y)).map(q=>q.id)):null;
       const holders=desc.filter(f=>f[3].includes(ai.id)&&f[3].includes(aj.id)).map(r=>{
        const q=P1.find(x=>x.id===r[0]); const trims=[...E(q)].map(y=>[y,next.M.edges.get(y)?.curve.type]);
        const nativeRadius=q.surface.r??null,axis=q.surface.a??null,edgeAxis=ed.curve.d??null;
        const n=[ai,aj].map(f=>f.surface.n?G.mul(f.surface.n,f.sameSense?1:-1):null);
        let shape=null;
        if(D1&&ed.curve.type==='circle'&&r[1]==='cone')shape=physicalCandidate(prev,next,ai,aj,e,D1,r,D2);
        if(D1&&ed.curve.type==='line'&&r[1]==='cylinder'&&n.every(x=>x)&&axis&&edgeAxis){
         const delta=G.sub(q.surface.p,prev.M.vertices.get(ends[0]).p), dot=G.dot(n[0],n[1]);
         const predicted=G.mul(G.add(n[0],n[1]),-D1/(1+dot));
         const axisMatch=1-Math.abs(G.dot(axis,edgeAxis));
         const dist=v=>G.norm(G.cross(axis,v));
         const tangent=trims.map(([ti,tt])=>{
          const te=next.M.edges.get(ti),old=[ai,aj].filter(f=>P1.some(x=>x.id===f.id&&E(x).has(ti)));
          return old.map(f=>[f.id,Math.abs(G.dot(f.surface.n,G.sub(q.surface.p,f.surface.p)))-nativeRadius]);
         }).flat();
         shape={dot,nativeRadius,axisMatch,error:dist(G.sub(delta,predicted)),wrongOffset:dist(G.add(delta,predicted)),
                wrongD1:dist(G.sub(delta,G.mul(predicted,(D1+1e-6)/D1))),tangent};
        }
        if(D1&&D2&&ed.curve.type==='line'&&r[1]==='plane'&&fw.length===1&&n.every(x=>x)){
         const inward=fw[0].map(sameBodyFaceID);
         if(inward.every(x=>x?.surface.type==='plane')){
          const anchor=prev.M.vertices.get(ends[0]).p,direction=ed.curve.d;
          const projection=(u,v)=>G.unit(G.sub(G.mul(v,G.dot(u,v)),u));
          const U=[projection(n[1],n[0]),projection(n[0],n[1])];
          const planes=inward.map(x=>x.surface);
          function intersect(a,p){return G.add(a,G.mul(direction,G.dot(p.n,G.sub(p.p,a))/G.dot(p.n,direction)));}
          const later=[ai,aj].map(f=>P1.find(x=>x.id===f.id));
          const actual=later.map(l=>[...E(l)].filter(k=>E(q).has(k)));
          if(actual.every(z=>z.length===1)){
           const vertices=actual.map(([z])=>next.M.edges.get(z).v.map(v=>next.M.vertices.get(v).p));
           const check=(x,y)=>U.map((u,i)=>{
            const line=G.add(anchor,G.mul(u,i?y:x)),V=planes.map(p=>intersect(line,p));
            return Math.min(Math.max(G.dist(V[0],vertices[i][0]),G.dist(V[1],vertices[i][1])),
                            Math.max(G.dist(V[0],vertices[i][1]),G.dist(V[1],vertices[i][0])));
           });
           const offsets=U.map((u,i)=>G.dot(u,G.sub(vertices[i][0],anchor)));
           shape={trims:actual.flat(),offsets,corner:check(D1,D1*Math.tan(D2)),opposite:check(-D1,-D1*Math.tan(D2)),
                  wrongD1:check(D1+1e-6,(D1+1e-6)*Math.tan(D2)),wrongD2:check(D1,D1*Math.tan(D2+Math.PI/180))};
          }
         }
        }
        return {face:r[0],kind:r[1],supports:r[3],trims,shape};
       });
       scopes.push({supports:[ai.id,aj.id],e,type:ed.curve.type,ends,incident,fw,rev,holders});
      }
     }
     combin.push({record:records[i/4].offset,scopes});
    }
    group.prior.push({id,previous:prev.id,feature:prev.own.get(pb)??null,counts:choices.map(q=>q.map(f=>[f.id,f.surface.type])),desc,combin});
   }
   out.groups.push(group);
  }
  output.push(out);
 }
}
assert.equal(plan.size,0);
const checked=[],T=1e-9;
for(const q of output)for(const g of q.groups){
 assert.equal(g.prior.length,1);
 const A=archive.get(q.f+':'+g.offset),[prior]=g.prior;
 const G0={file:q.f,version:q.c,stream:q.stream,owner:g.owner,bodyAtom:g.bodyAtom,D1:g.D1,D2:g.D2,
           earlier:prior.previous,later:prior.id,records:[]};
 for(const c of prior.combin){
  const good=c.scopes.filter(s=>s.ends?s.fw.length===1:s.type==='circle');
  assert.equal(good.length,1);
  const [s]=good;
  const surfaces=s.holders.filter(h=>h.shape&&(!s.ends||s.fw[0].every(f=>h.supports.includes(f))));
  assert.equal(surfaces.length,1);
  const [h]=surfaces;
  if(s.ends){
   assert(!s.rev.length&&s.fw[0].every((f,i)=>s.incident[i].includes(f)));
   if(h.kind==='plane'){
    assert(h.shape.corner.every(v=>v<T)&&h.shape.wrongD1.every(v=>v>T)&&h.shape.wrongD2[1]>T);
   }else{
    assert.equal(h.kind,'cylinder');
    assert(Math.abs(h.shape.nativeRadius-g.D1)<T&&h.shape.axisMatch<1e-12&&h.shape.error<T&&h.shape.wrongD1>T);
    assert(h.shape.tangent.length===2&&h.shape.tangent.every(([,v])=>Math.abs(v)<T));
   }
  }else{
   assert.equal(h.kind,'cone');
   const named=[...new Set(prior.counts.slice(2).flat().map(f=>f[0]))];
   assert.equal(named.length,1);assert(s.supports.includes(named[0]));
   assert(h.shape.trim<T&&h.shape.wrong>T&&h.shape.axes<1e-12&&h.shape.radiusError<1e-12);
  }
  G0.records.push({offset:c.record,supports:s.supports,edge:s.e,endpointFaces:s.fw[0]??null,face:h.face,
                   kind:h.kind,competingEdges:c.scopes.filter(x=>x.e!==s.e).map(x=>x.e),shape:h.shape});
 }
 checked.push({...G0,archiveRecords:A.records});
}
assert.equal(checked.length,groups.length);
console.log(JSON.stringify(checked.sort((a,b)=>a.file.localeCompare(b.file)||a.owner-b.owner)));
