'use strict';

// Select finite parallel cap levels before comparing the predicted distances.
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib');
const {createHash}=require('node:crypto');
const [root,maps,reader,source]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {dot,sub,cross,norm,unit}=require(reader+'/src/geom/eval');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const W=new Map(), counts={}, rows=[],E=1e-9,A=1e-12;
const codec={inflate:zlib.inflateSync,inflateRaw:zlib.inflateRawSync};
function bump(k,n=1){counts[k]=(counts[k]??0)+n;}
for(const r of JSON.parse(fs.readFileSync(source,'utf8')).rows){
  const [h,i,code,at,pos,owner,child,mode,direction,form,pose,O,N,levels]=r;
  if(!W.has(h))W.set(h,new Map());
  const q=W.get(h);if(!q.has(i))q.set(i,[]);
  q.get(i).push({h,i,code,at,pos,owner,child,mode,direction,form,pose,O,N,levels});
}
function view(nodes,Q,stage){
  const N=new Map(nodes.map(x=>[x.index,x])), last=new Map(), faces=[];
  const needed=new Set(Q.map(q=>q.owner));
  for(const n of nodes){
    if(n.type!==81)continue;
    const label=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
    if(label==='LAST_BODY_MODIFYING_FEATURE_ID'){
      const values=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
      if(values.length===1)last.set(n.values.owner,values[0]);
      continue;
    }
    if(label!=='FACE_ID_2001')continue;
    const words=N.get(n.values.fields[2])?.values?.values;
    if(!words||words.length<4||!needed.has(words[1]))continue;
    const f=N.get(n.values.owner),s=N.get(f?.values.surface);
    if(f?.type!==14||s?.type!==50)continue;
    const sh=N.get(f.values.shell)||N.get(f.values.front_shell);
    if(!sh?.values.body||!s.values.normal||!s.values.pvec)continue;
    faces.push([words[1],sh.values.body,f.values.node_id??f.index,s.values.pvec,s.values.normal]);
  }
  return Q.map(q=>{
    const B=new Map();
    for(const [owner,body,id,p,v]of faces){
      if(owner!==q.owner||last.get(body)!==owner||norm(cross(unit(v),unit(q.N)))>A)continue;
      if(!B.has(body))B.set(body,[]);
      const levels=B.get(body),z=dot(sub(p,q.O),q.N),prev=levels.find(x=>Math.abs(x[0]-z)<=E);
      if(prev)prev[1].push(id);else levels.push([z,[id]]);
    }
    const viable=[...B].flatMap(([id,l])=>l.length===2?[[id,l.sort((x,y)=>x[0]-y[0])]]:[]);
    return [stage,viable];
  });
}
const error=(a,b)=>Math.max(...a.map((t,k)=>Math.abs(t-b[k])));
for(const file of fs.readdirSync(root,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(file)||file.split(path.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(path.join(root,file)),h=createHash('sha256').update(raw).digest('hex'),Q=W.get(h.slice(0,8));
  if(!Q)continue;W.delete(h.slice(0,8));
  const ix=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps,h+'.json.gz')))),S=P.streams(raw,codec);
  for(const [i,work]of Q){
    const name=ix.streams.find(s=>s.id===i).name,p=name.replace(/-ResolvedFeatures$/,'-Partition');
    const legacy=/(^|\/)Config-0-ResolvedFeatures$/.test(name)&&ix.streams.filter(s=>/Config-\d+-ResolvedFeatures$/.test(s.name)).length===1;
    const archive=S[p]??S[p.split('/').at(-1)]??(legacy?S[name.replace(/Config-0-ResolvedFeatures$/,'Partition')]??S.Partition:null);
    const St=[];
    if(archive){
      const blocks=P.sections(archive,0,codec).out;
      for(const [j,b]of blocks.entries()){
        if(b.kind!=='partition')continue;
        const bytes=Buffer.from(b.body),parsed=XT.parse(bytes,true);
        if(parsed.error)continue;
        St.push(view(parsed.nodes,work,[j,null]));
        if(blocks[j+1]?.kind!=='deltas')continue;
        const C=[];
        const r=delta(Buffer.from(blocks[j+1].body),{bytes,parsed},XT,(g,live)=>{
          C.push(view([...live.values()],work,[j,g.id]));
        });
        if(!r.error&&!Object.keys(r.mismatch??{}).length)St.push(...C);
      }
    }
    for(const [j,q]of work.entries()){
      const primary=[],fallback=[];
      for(const set of St){
        const [stage,possible]=set[j];
        if(possible.length!==1)continue;
        const [body,fields]=possible[0],value=fields.map(x=>x[0]);
        (stage[1]===null?primary:fallback).push([stage,body,fields.map(x=>x[1]),value]);
      }
      const source=primary.length?primary:fallback, chosen=source[0];
      bump('predictions');bump('nativeReadable',+Boolean(St.length));
      if(!chosen||source.some(x=>error(x[3],chosen[3])>E)){
        bump(chosen?'differentEligibleLevels':'noEligibleCaps');
        rows.push([q.h,q.i,q.code,q.at,q.owner,q.child,q.mode,q.direction,q.form,q.pose,null,null]);
        continue;
      }
      const [stage,body,ids,v]=chosen;
      const e=error(v,q.levels), flipped=error(v,q.levels.map(x=>-x).reverse());
      const shifted=error(v,q.levels.map(x=>x+1e-6)), lo=q.levels[0],hi=q.levels[1];
      const uncentred=q.mode===6?Math.min(error(v,[0,hi-lo]),error(v,[lo-hi,0])):null;
      bump('eligibleBeforeLevelComparison');bump('withinTolerance',+(e<=E));bump('exactLevels',+(e===0));
      bump('shiftedMatches',+(shifted<=E));bump('oppositeBlindDirection',+(q.mode===0&&flipped<=E));
      bump('uncentredHalfExtentAlternative',+(uncentred!==null&&uncentred<=E));bump('selectedMode:'+q.mode);
      if(e<=E)bump('matchingMode:'+q.mode);
      rows.push([q.h,q.i,q.code,q.at,q.owner,q.child,q.mode,q.direction,q.form,q.pose,[stage,body,ids],[e,flipped,shifted,uncentred]]);
    }
  }
}
if(W.size)throw Error('missing fixtures');
rows.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[3]-b[3]);
console.log(JSON.stringify({counts,rows},null,1));
