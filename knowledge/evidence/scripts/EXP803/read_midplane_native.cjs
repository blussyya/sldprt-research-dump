'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,maps]=process.argv.slice(2).map(k=>p.resolve(k));
const P=require(p.join(reader,'src/parasolid/partition.js'));
const xt=require(p.join(reader,'src/parasolid/xt.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
// Compare only bodies whose last modifying feature is the indexed extrusion.
const target=new Map([['5b4e6bab',13000]]);
const seen=new Set();
function measure(X){
 const N=new Map(X.map(x=>[x.index,x]));
 const atoms=new Map(),mods=new Map();
 for(const n of X){
  if(n.type!==81)continue;
  const D=N.get(n.values.definition);
  const key=N.get(D?.values?.identifier)?.values?.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(key))continue;
  const fields=n.values.fields.flatMap(i=>{
   const q=N.get(i);
   return q?.type===82?Array.from(q.values.values):[];
  });
  if(fields.length!==1)continue;
  (key==='ATOM_ID_2001'?atoms:mods).set(n.values.owner,fields[0]);
 }
 const ownerBody=f=>N.get(f.values.shell)?.values?.body??N.get(f.values.front_shell)?.values?.body;
 const results=[];
 for(const [id,atom] of atoms){
  if(mods.get(id)!==30)continue;
  const faces=[];
  for(const f of X){
   if(f.type!==14||ownerBody(f)!==id)continue;
   const S=N.get(f.values.surface);
   if(![50,51].includes(S?.type))throw Error('unexpected mid-plane body surface');
   const loops=[];
   const dot=(x,y)=>x.reduce((a,b,i)=>a+b*y[i],0);
   const sub=(x,y)=>x.map((a,i)=>a-y[i]);
   const cross=(x,y)=>[x[1]*y[2]-x[2]*y[1],x[2]*y[0]-x[0]*y[2],x[0]*y[1]-x[1]*y[0]];
   const vec=x=>N.get(N.get(x.values.vertex).values.point).values.pvec;
   for(let i=f.values.loop;i;i=N.get(i).values.next){
    const start=N.get(i).values.fin;let j=start,guard=0;
    const vertices=[];
    do{
     const F=N.get(j),opp=N.get(F.values.other),E=N.get(F.values.edge);
     const c=N.get(E?.values?.curve),C=c?.type===133?N.get(c.values.basis_curve):c;
     const before=vec(opp),end=vec(F);
     if(![30,31].includes(C?.type))throw Error('unexpected mid-plane trim curve');
     let span=null,mid=null;
     if(C.type===31){
      if(c.type===133)throw Error('trimmed arc needs an independent midpoint');
      {
       const {centre,normal,x_axis,sense}=C.values;
       const U=cross(normal,x_axis);
       const at=pt=>{const D=sub(pt,centre);return Math.atan2(dot(D,U),dot(D,x_axis));};
       const first=N.get(E.values.fin), last=N.get(first.values.other);
       if(first.values.sense!=='+'||last.values.sense!=='-')throw Error('bad circular edge sense');
       const angle=at(vec(first))-at(vec(last));
       span=((sense==='+'?angle:-angle)+2*Math.PI)%(2*Math.PI);
       const t=at(vec(last))+(sense==='+'?span:-span)/2;
       mid=centre.map((v,k)=>v+C.values.radius*(x_axis[k]*Math.cos(t)+U[k]*Math.sin(t)));
      }
     }
     vertices.push([before,end,C.type,C.values.radius??null,E.index,span,mid]);
     j=F.values.forward;
     if(++guard>10000)throw Error('invalid mid-plane body loop');
    }while(j!==start);
    loops.push(vertices);
   }
   faces.push([f.index,S.type,S.values.pvec,S.values.normal??S.values.axis,S.values.radius??null,loops]);
  }
  results.push([atom,mods.get(id),faces]);
 }
 return results;
}
for(const folder of ['original','new','online']){
 const dir=p.join(root,'test files '+folder);
 for(const f of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(dir,f)),hash=createHash('sha256').update(bytes).digest('hex'),d=hash.slice(0,8);
  if(seen.has(d)||!target.has(d))continue;
  seen.add(d);
  const M=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,hash+'.json.gz'))));
  const all=P.streams(bytes),run=[];
  for(const s of M.streams.filter(q=>q.type==='Config-N-ResolvedFeatures')){
   if(!Buffer.from(all[s.name]??[]).includes(Buffer.from('moSketchChain_c'))||s.id!==8)continue;
   const key=s.name.replace(/-ResolvedFeatures$/,'-Partition');
   if(!(key in all)||M.version!==target.get(d))throw Error('mid-plane configuration mismatch');
   const framed=P.sections(Buffer.from(all[key]),0);
   if(framed.error)throw Error('mid-plane partition framing');
   const ar=framed.out;
   for(let i=0;i<ar.length;i++){
    if(ar[i].kind!=='partition')continue;
    const raw=Buffer.from(ar[i].body),x=xt.parse(raw,true),next=ar[i+1];
    if(x.error)throw Error('mid-plane native partition parse');
     run.push([s.id,i,'final',measure(x.nodes)]);
    if(next?.kind==='deltas'){
     const q=delta(Buffer.from(next.body),{bytes:raw,parsed:x},xt,(stage,live)=>{
      run.push([s.id,i,stage.id,measure([...live.values()])]);
     });
     if(q.error||Object.keys(q.mismatch??{}).length)throw Error('mid-plane native history replay');
    }
   }
  }
  console.log(JSON.stringify([d,target.get(d),run]));
 }
}

if(seen.size!==target.size)throw Error('missing a mid-plane fixture');
