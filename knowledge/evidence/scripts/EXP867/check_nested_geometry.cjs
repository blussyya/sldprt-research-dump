'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const {execFileSync}=require('node:child_process'),assert=require('node:assert/strict');
const P=require(p.join(reader,'src/parasolid/partition')),X=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native')),{topology}=require(p.join(reader,'src/parasolid/topology'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const G=require(p.join(reader,'src/geom/eval'));
const run=(script,input)=>execFileSync('python3',['-B',p.join(__dirname,script),root,maps],{input,maxBuffer:4e6});
const summary=run('read_nested_selectors.py');
const params=new Map(JSON.parse(run('read_nested_parameters.py',summary)).map(q=>[q[0]+':'+q[3],q]));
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
  const wants=C.r.filter(q=>q[5]===q[8].length&&q[6]?.length===4);
  const owners=new Set(wants.map(q=>q[6][2]));
  if(!owners.size){output.push({...out,unmatchedNestedCount:C.r.map(q=>[q[0],q[5],q[8].length])});continue;}
  const relations=new Map(),scope=new Map();
  function physicalCandidate(prev,next,centre,v,edge,d,desc,angle){
   const source=prev.M.edges.get(edge),newFace=next.M.faces.find(f=>f.id===desc[0]);
   if(source.curve.type!=='circle'||source.v||!newFace)return null;
   if(!['cone','torus'].includes(newFace.surface.type))return null;
   if(newFace.surface.type==='cone'&&!Number.isFinite(angle))return null;
   const [plane,cyl]=[centre,v].sort((a,b)=>a.surface.type==='plane'?-1:1);
   if(plane.surface.type!=='plane'||cyl.surface.type!=='cylinder')return null;
   const wall=cyl.sameSense?-1:1,out=G.mul(plane.surface.n,plane.sameSense?-1:1);
   const r=source.curve.r,o=source.curve.c,a=newFace.surface;
   const R=[...E(newFace)].map(k=>next.M.edges.get(k));
   if(R.length!==2||R.some(e=>e.curve.type!=='circle'||e.v))return null;
   function predict(x,theta=angle,sign=1){
    const z=a.type==='cone'?x*Math.tan(theta):x;
    const shifted=G.add(o,G.mul(out,z*sign));
    const A=[[o,r+wall*x],[shifted,r]];
    const m=A.map(([c,r])=>R.map(e=>Math.max(G.dist(c,e.curve.c),Math.abs(r-e.curve.r))));
    return Math.min(Math.max(m[0][0],m[1][1]),Math.max(m[0][1],m[1][0]));
   }
   const trim=predict(d),wrong=predict(d+1e-6);
   const axes=Math.abs(Math.abs(G.dot(a.a,source.curve.n))-1);
   const shifted=G.add(o,G.mul(out,d));
   const centreError=a.type==='torus'?G.dist(a.c,shifted):null;
   const radiusError=a.type==='torus'?Math.max(Math.abs(a.R-(r+wall*d)),Math.abs(a.r-d)):Math.abs(a.angle-angle);
   return {edge,face:newFace.id,kind:a.type,trim,wrong,axes,centreError,radiusError,arcRadius:r,
           reversedNormal:predict(d,angle,-1),wrongAngle:a.type==='cone'?predict(d,angle+Math.PI/180):null};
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
    if(choices.length===3)for(const a0 of choices[0])for(const a1 of choices[1])for(const a2 of choices[2]){
     const W=[a0,a1,a2];
     if(new Set(W.map(f=>f.id)).size!==3)continue;
     for(const centre of W){
      const O=W.filter(f=>f.id!==centre.id),S=O.map(v=>shared(centre,v));
      if(S.every(k=>k.length===1)&&S[0][0]!==S[1][0]){
       const descendants=O.map(v=>P1.filter(f=>!F.some(q=>q.id===f.id)&&P1.some(w=>w.id===v.id&&shared(w,f).length)&&
                                P1.some(w=>w.id===centre.id&&shared(w,f).length)).map(q=>[q.id,q.surface.type,q.surface.r??null]));
       combin.push({faces:W.map(f=>f.id),centre:centre.id,others:O.map(f=>f.id),edges:S.flat(),descendants,
                    earlier:W.map(f=>f.surface.type),geometry:O.map((v,j)=>
                     descendants[j].length===1&&D1?physicalCandidate(prev,next,centre,v,S[j][0],D1,descendants[j][0],D2):null)});
      }
     }
    }
    group.prior.push({id,previous:prev.id,feature:prev.own.get(pb)??null,counts:choices.map(q=>q.length),combin});
   }
   out.groups.push(group);
  }
  output.push(out);
 }
}
assert.equal(plan.size,0);
const checks=[];
for(const q of output)for(const g of q.groups){
 const shapes=new Map();
 for(const prior of g.prior)for(const v of prior.combin){
  if(v.geometry.some(e=>!e))continue;
  const k=JSON.stringify([prior.id,prior.previous,v.centre,[...v.edges].sort((a,b)=>a-b)]);
  if(!shapes.has(k))shapes.set(k,[]);
  shapes.get(k).push({v,prior});
 }
 assert.equal(shapes.size,1);
 const entries=[...shapes.values()][0],{v,prior}=entries[0];
 const T=1e-9;
 for(const e of v.geometry){
  assert(e.trim<T&&e.wrong>T&&e.reversedNormal>T&&e.axes<1e-12);
  if(e.kind==='torus')assert(e.centreError<T&&e.radiusError<T);
  else assert(e.radiusError<1e-12&&e.wrongAngle>T);
 }
 checks.push({file:q.f,version:q.c,stream:q.stream,offset:g.offset,owner:g.owner,bodyAtom:g.bodyAtom,
              D1:g.D1,D2:g.D2,newState:prior.id,oldState:prior.previous,oldOwner:prior.feature,
              centre:v.centre,centreType:v.earlier[v.faces.indexOf(v.centre)],otherFaces:v.others,
              aliases:entries.length,edges:v.geometry});
}
const exceptions=output.flatMap(q=>(q.unmatchedNestedCount??[]).map(([offset,count,observed])=>
 ({file:q.f,version:q.c,stream:q.stream,offset,count,observed})));
assert.equal(checks.length+exceptions.length,D.counts.bodyCarrier);
console.log(JSON.stringify({counts:D.counts,checks:checks.sort((a,b)=>a.file.localeCompare(b.file)),
                            exceptions:exceptions.sort((a,b)=>a.file.localeCompare(b.file)||a.offset-b.offset)}));
