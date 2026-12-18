'use strict';
const fs=require('node:fs'),p=require('node:path'),{createHash}=require('node:crypto');
const [root,reader]=process.argv.slice(2).map(d=>p.resolve(d));
const P=require(p.join(reader,'src/parasolid/partition.js')),xt=require(p.join(reader,'src/parasolid/xt.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const seen=new Set(),output=[],counts={};
const sha=b=>createHash('sha256').update(b).digest('hex');
const add=(k,v=1)=>counts[k]=(counts[k]??0)+v;
function table(z){
 const by=new Map(z.nodes.map(n=>[n.index,n]));
 const strings=new Map();
 for(const attr of z.nodes.filter(n=>n.type===81)){
  const def=by.get(attr.values.definition),token=by.get(def?.values?.identifier)?.values?.string;
  const owner=by.get(attr.values.owner);
  for(const k of attr.values.fields){
   const node=by.get(k);if(node?.type!==84)continue;
   const value=node.values.values;
   const seq=typeof value==='string'?[value]:Array.from(value??[]);
   for(const s of seq){
    if(typeof s!=='string'||!/^[0-9a-f-]{36}$/i.test(s))continue;
    const key=sha(s);
    if(!strings.has(key))strings.set(key,[]);
    strings.get(key).push([token??null,owner?.type??null,owner?.index??null,owner?.values?.node_id??null,attr.index,node.index]);
   }
  }
 }
 return strings;
}


function attrs(buf){
 const out=[];
 for(let g=buf.indexOf(Buffer.from(P.GUID));g>=4;g=buf.indexOf(Buffer.from(P.GUID),g+1)){
  const end=g+buf.readUInt32LE(g-4);
  if(end>buf.length)continue;
  const q=P.sections(buf.subarray(0,end),g-4);
  if(q.error||q.out.length!==1)continue;
  const z=xt.parse(q.out[0].body,true);
  if(z.error||topology(z).errors.length)continue;
  const T=table(z);
  out.push([g-4,end,z.nodes.filter(n=>n.type===14).length,T]);
 }
 return out;
}
for(const folder of ['test files new','test files original','test files online']){
 const base=p.join(root,folder);
 for(const rel of fs.readdirSync(base,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(base,rel)),d=sha(raw);
  if(seen.has(d))continue;seen.add(d);
  let all;
  try{all=P.streams(raw);}catch{add('unsupportedReaders');continue;}
  const sections=new Map();
  const configs=Object.keys(all).filter(x=>/Config-\d+-ResolvedFeatures$/.test(x));
  for(const name of configs){
   const cfg=name.match(/(Config-\d+)-ResolvedFeatures$/)[1];
   let k=cfg+'-FeatureBodies/LocalBodies';
   if(!all[k]&&configs.length===1&&cfg==='Config-0'&&all.LocalBodies)k='LocalBodies';
   if(!all[k])continue;
   const buf=Buffer.from(all[name]);
   if(!sections.has(k))sections.set(k,attrs(Buffer.from(all[k])));
   const A=sections.get(k);
   if(!A.length)continue;
   add('configsWithNativeLocalBodies');
   const hits=[],marker=Buffer.from('fffeff24','hex');
   for(let at=buf.indexOf(marker);at>=0;at=buf.indexOf(marker,at+4)){
    if(at+76>buf.length)continue;
    const text=buf.subarray(at+4,at+76).toString('utf16le');
    if(!/^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(text))continue;
    add('countedGuidStrings');
    const token=sha(text),owners=A.flatMap(([start,end,n,dict])=>(dict.get(token)??[]).filter(q=>q[0]==='SW_INTERNAL_BODY_NAME'&&(q[1]===14||q[1]===12))
                                                         .map(q=>[start,end,n,...q]));
    if(owners.length===1){
     hits.push([at,at+76,token,owners[0]]);
     add(owners[0][4]===14?'uniqueFaceStrings':'uniqueBodyStrings');
    }else if(owners.length>1){
     add('ambiguousStrings');hits.push([at,at+76,token,owners]);
    }else add('unmatchedStrings');
   }
   if(hits.length)output.push([d,name,k,A.map(q=>q.slice(0,3)),hits]);
  }
 }
}
console.log(JSON.stringify({counts,rows:output.sort()},null,2));
