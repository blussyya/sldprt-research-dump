'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,maps]=process.argv.slice(2).map(k=>p.resolve(k));
const P=require(p.join(reader,'src/parasolid/partition.js'));
const xt=require(p.join(reader,'src/parasolid/xt.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const target=new Map([['636b653d',[12000,.001905]],['f6facc43',[18000,.2032]],['86514282',[14000,.0019]]]);
const seen=new Set();
function measure(X,r){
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
 const groups=new Map(),values=new Map(),hits=[];
 for(const v of X){
  if(v.type!==14)continue;
  const S=N.get(v.values.surface);
  if(S?.type!==51)continue;
  const owner=N.get(v.values.shell)?.values?.body??N.get(v.values.front_shell)?.values?.body;
  if(!Number.isFinite(S.values.radius))throw Error('non-finite native radius');
  if(!owner)continue;
  const a=atoms.get(owner),mod=mods.get(owner), bank=values.get(a)??new Set(); bank.add(S.values.radius);values.set(a,bank);
  const key=JSON.stringify([owner,S.values.pvec,S.values.axis]);
  if(!groups.has(key))groups.set(key,new Set());
  groups.get(key).add(S.values.radius);
  if(Math.abs(S.values.radius-r)<=1e-9)hits.push([a,mod,v.index,S.values.radius]);
 }
 return {hits,radii:[...values].map(([id,V])=>[id,[...V].sort((a,b)=>a-b)]),pairs:[...groups.values()].filter(w=>w.size>=2).map(w=>[...w].sort((a,b)=>a-b))};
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
   if(!Buffer.from(all[s.name]??[]).includes(Buffer.from('moTemplateSheetMetal_c')))continue;
   const key=s.name.replace(/-ResolvedFeatures$/,'-Partition');
   if(!(key in all)||M.version!==target.get(d)[0])throw Error('sheet template configuration mismatch');
   const framed=P.sections(Buffer.from(all[key]),0);
   if(framed.error)throw Error('sheet template partition framing');
   const ar=framed.out;
   for(let i=0;i<ar.length;i++){
    if(ar[i].kind!=='partition')continue;
    const raw=Buffer.from(ar[i].body),x=xt.parse(raw,true),next=ar[i+1];
    if(x.error)throw Error('sheet template native partition parse');
    const radius=target.get(d)[1];
    run.push([s.id,i,'final',measure(x.nodes,radius)]);
    if(next?.kind==='deltas'){
     const q=delta(Buffer.from(next.body),{bytes:raw,parsed:x},xt,(stage,live)=>{
      run.push([s.id,i,stage.id,measure([...live.values()],radius)]);
     });
     if(q.error||Object.keys(q.mismatch??{}).length)throw Error('sheet template native history replay');
    }
   }
  }
  console.log(JSON.stringify([d,target.get(d)[0],run]));
 }
}

if(seen.size!==target.size)throw Error('missing a sheet template fixture');
