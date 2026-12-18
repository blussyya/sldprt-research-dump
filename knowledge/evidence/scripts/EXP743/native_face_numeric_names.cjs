'use strict';
const fs=require('node:fs'),p=require('node:path'),{createHash}=require('node:crypto');
const [root,reader,manifest]=process.argv.slice(2).map(d=>p.resolve(d));
const P=require(p.join(reader,'src/parasolid/partition.js')),xt=require(p.join(reader,'src/parasolid/xt.js'));
const proof=new Map(JSON.parse(fs.readFileSync(manifest,'utf8')).rows.map(r=>[r[0],r]));
const output=[],seen=new Set();

function parseNative(b,start,end){
 const x=P.sections(b.subarray(0,end),start).out;
 if(x.length!==1)throw Error('missing native body frame');
 const result=xt.parse(x[0].body,true);
 if(result.error)throw Error(result.error);
 const N=new Map(result.nodes.map(q=>[q.index,q])), F=result.nodes.filter(x=>x.type===14);
 const ord=new Map(),owner=new Map(),adj=new Map();
 for(const attr of result.nodes.filter(x=>x.type===81)){
  const def=N.get(attr.values.definition),name=N.get(def?.values?.identifier)?.values?.string;
  if(name!=='FACE_ID_2001'||N.get(attr.values.owner)?.type!==14)continue;
  const field=N.get(attr.values.fields[2]);
  if(field?.type!==82||!Number.isInteger(field.values.values[4]))continue;
  if(ord.has(attr.values.owner))throw Error('several ordinal attributes on one face');
  ord.set(attr.values.owner,[field.values.values[4],attr.index,field.index]);
  const v=owner.get(field.values.values[4])??[];
  v.push(attr.values.owner);owner.set(field.values.values[4],v);
 }
 for(const face of F){
  const neighbors=new Set();
  for(let l=face.values.loop;l;l=N.get(l).values.next){
   const h=N.get(l).values.fin;
   if(!h)continue;
   let t=h;
   do{
    const f=N.get(t).values;
    const j=N.get(N.get(f.other)?.values?.loop)?.values?.face;
    if(j&&j!==face.index)neighbors.add(j);
    t=f.forward;
   }while(t!==h);
  }
  adj.set(face.index,neighbors);
 }
 const ranked=new Map(F.slice().sort((a,b)=>a.values.node_id-b.values.node_id).map((f,k)=>[f.index,k]));
 return {N,F,adj,ord,owner,ranked};
}
for(const group of ['test files original','test files new','test files online']){
 const dir=p.join(root,group);
 for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(dir,rel)), d=createHash('sha256').update(raw).digest('hex').slice(0,8);
  if(!proof.has(d)||seen.has(d))continue;
  seen.add(d);
  const all=P.streams(raw),q=proof.get(d);
  const cfg=Object.keys(all).filter(k=>k.endsWith('-ResolvedFeatures'));
  if(cfg.length!==1)throw Error('unexpected body configuration count');
  const B=Buffer.from(all[cfg[0]]),L=Buffer.from(all[cfg[0].replace(/^(?:Contents\/)?(Config-\d+)-ResolvedFeatures$/,'$1-FeatureBodies/LocalBodies')]);
  const cache=new Map(), census={}, out=[];
  const add=(key,k=1)=>census[key]=(census[key]??0)+k;
  // For this archive only, the earlier live reader identified this short name and link class pair.
  const mark=Buffer.from('b3800000b580','hex');
  for(const [j,[a,z,guids,owners]] of q[2].entries()){
   const face=owners.filter(x=>x[5]===14);
   if(face.length!==1)throw Error('expected one native owner per imported face');
   const [[ix,start,end,total,token,kind,f,number,attribute,field]]=face;
   if(!cache.has(start)){
    const body=parseNative(L,start,end);
    cache.set(start,body);
    for(const face of body.F){
      const index=body.ord.get(face.index)?.[0];
      add('allNativeFacesInMatchedBodies');
      add('allNativeFacesWithNumericAttribute',Number.isInteger(index));
      add('allNativeNodeIdRanksMatch',index===body.F.length-1-body.ranked.get(face.index));
    }
   }
   const G=cache.get(start), own=G.ord.get(f);
   if(!own)throw Error('face missing independent numeric attribute');
   const [ordinal,ownAttr,ownField]=own;
   const orderMatches=ordinal===q[2].length-1-j;
   const rankMatches=ordinal===total-1-G.ranked.get(f);
   add('rows');add('numericOwnerUnique',G.owner.get(ordinal).length===1);
   add('recordDescending',orderMatches);add('recordAscending',ordinal===j);
   add('recordDescendingShifted',ordinal===q[2].length-j||ordinal===q[2].length-2-j);
   add('nodeIdRankDescending',rankMatches);
   let names=[];
   if(d==='a4ecc6f5'){
    const last=guids[ix];
    const local=new Set();
    for(let at=B.indexOf(mark,a);at>=0&&at<last;at=B.indexOf(mark,at+mark.length)){
     if(B.readUInt32LE(at+8)!==25)continue;
     const n=B.readUInt32LE(at+16), targets=G.owner.get(n)??[];
     if(targets.length!==1)throw Error('source alias ordinal is not unique');
     names.push([at,n,targets[0]]);local.add(targets[0]);add('resolvedNeighborNameWords');
    }
    const expected=new Set([f,...G.adj.get(f)]);
    const missing=[...expected].filter(v=>!local.has(v)).sort((a,b)=>a-b);
    const extra=[...local].filter(v=>!expected.has(v)).sort((a,b)=>a-b);
    add('includesOwnOrdinal',local.has(f));
    add('fullFinStar',!extra.length&&!missing.length);
    add('onlyMissingAdjacent',!extra.length&&missing.length>0);
    add('onlyAdditionalNamedFaces',extra.length>0&&!missing.length);
    add('mixedDifference',extra.length>0&&missing.length>0);
    add('allExtra',extra.length);add('allMissing',missing.length);
    out.push([a,z,f,number,ordinal,ownAttr,ownField,names,missing,extra]);
   }else out.push([a,z,f,number,ordinal,ownAttr,ownField,names]);
  }
  output.push([d,census,out]);
 }
}
console.log(JSON.stringify({rows:output.sort()},null,2));
