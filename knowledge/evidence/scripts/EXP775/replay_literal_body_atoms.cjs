'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,maps,input]=process.argv.slice(2).map(x=>p.resolve(x));
const includeHistory=process.env.HISTORY==='1';
const P=require(p.join(reader,'src/parasolid/partition.js'));
const xt=require(p.join(reader,'src/parasolid/xt.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const W=new Map(),out=[],stats={};
const add=(k,v=1)=>stats[k]=(stats[k]??0)+v;
for(const r of JSON.parse(fs.readFileSync(input,'utf8')).rows){
 if(!r[5].length)continue;
 if(!W.has(r[0]))W.set(r[0],[]);
 W.get(r[0]).push(r);
}
function bodyAtoms(native){
 const N=new Map(native.map(n=>[n.index,n])),result=new Map();
 const bodyMods=new Map(),faceCounts=new Map();
 for(const f of native.filter(n=>n.type===14)){
  const owner=N.get(f.values.shell)?.values.body??N.get(f.values.front_shell)?.values.body;
  if(owner)faceCounts.set(owner,(faceCounts.get(owner)??0)+1);
 }
 for(const n of native.filter(v=>v.type===81)){
  const owner=N.get(n.values.owner);
  if(owner?.type!==12)continue;
  const def=N.get(n.values.definition),identifier=N.get(def?.values?.identifier);
  if(def?.type!==80||identifier?.type!==79)continue;
  const label=identifier.values.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(label))continue;
  const value=n.values.fields.flatMap(ref=>{
   const f=N.get(ref);
   return f?.type===82?Array.from(f.values.values??[]):[];
  });
  if(value.length!==1)continue;
  if(label==='LAST_BODY_MODIFYING_FEATURE_ID'){bodyMods.set(owner.index,value[0]);continue;}
  if(!result.has(value[0]))result.set(value[0],[]);
  result.get(value[0]).push([owner.index,owner.values.body_type,n.index,null,faceCounts.get(owner.index)??0]);
 }
 for(const rows of result.values())for(const r of rows)r[3]=bodyMods.get(r[0])??null;
 return result;
}
const required={moCompSolidBody_c:1,moCompSurfaceBody_c:3,moCompWireBody_c:2};
for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(dir,rel)),sha=createHash('sha256').update(raw).digest('hex'),d=sha.slice(0,8);
  if(!W.has(d))continue;
  const M=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
  if(M.sha!==sha)throw Error('fixture identity');
  const streams=P.streams(raw);
  for(const [_,i,code,name,na,refs] of W.get(d)){
   if(M.streams[i].name!==name||M.version!==code)throw Error('scope identity');
   const cfg=name.replace(/-ResolvedFeatures$/,'');
   const canonical=cfg+'-Partition',b=streams[canonical];
   if(!b){add('configurationWithNoOwnPartition');continue;}
   const parts=P.sections(b,0).out,native=[];
   for(let j=0;j<parts.length;j++){
    if(parts[j].kind!=='partition')continue;
    const raw=Buffer.from(parts[j].body),X=xt.parse(raw,true);
    if(X.error){add('stoppedNativeParses');continue;}
    native.push(['final',null,bodyAtoms(X.nodes)]);
    const nxt=parts[j+1];
    if(!includeHistory||nxt?.kind!=='deltas')continue;
    const snapshots=[];
    const q=delta(Buffer.from(nxt.body),{bytes:raw,parsed:X},xt,(stage,live)=>snapshots.push([
        stage.header[4]?'fork':'main',stage.id,bodyAtoms([...live.values()])
    ]));
    if(q.error||Object.keys(q.mismatch??{}).length){add('stoppedNativeHistory');continue;}
    native.push(...snapshots);
   }
   add('nativeStates',native.length);
   const rows=[];
   for(const r of refs){
    const [at,tagEnd,a,z,kind,t,n,x,y,ax,ay]=r;
    const same=[];
    for(const [state,stage,B] of native){
     const scopes=[B.get(x)??[],B.get(y)??[]];
     if(scopes.some(v=>v.length))same.push([state,stage,...scopes]);
    }
    add('literalScopes');
    add('bothCheckedConfigAtoms',Number(!!ax&&!!ay));
    add('bothSameAtom',Number(x===y));
    for(const [num,j] of [[0,x],[1,y]]){
     const p0=same.filter(q=>q[2+num].length);
     const good=p0.filter(q=>q[2+num].length===1&&q[2+num][0][1]===required[kind]);
     add('atom'+num+'SomeNative',Number(p0.length>0));
     add('atom'+num+'MatchesType',Number(good.length>0));
     add('atom'+num+'MatchesTypedConfigAtom',Number(good.length>0&&!!(num===0?ax:ay)));
     add('atom'+num+'MultipleFaceCounts',Number(new Set(good.map(q=>q[2+num][0][4])).size>1));
     add('atom'+num+'MatchesFinalType',Number(good.some(q=>q[0]==='final')));
     add('atom'+num+'MatchesEarlierType',Number(good.some(q=>q[0]!=='final')));
     add('atom'+num+'OnlyEarlierType',Number(good.length>0&&good.every(q=>q[0]!=='final')));
     add('atom'+num+'DifferentNativeType',Number(p0.some(q=>q[2+num].every(v=>v[1]!==required[kind]))));
    }
    rows.push([at,tagEnd,a,z,kind,t,n,x,y,ax,ay,same]);
   }
   out.push([d,i,code,native.length,rows]);
  }
  W.delete(d);
 }
}
if(W.size)throw Error('missing a selected part');
console.log(JSON.stringify({counts:stats,rows:out.sort()},null,2));
