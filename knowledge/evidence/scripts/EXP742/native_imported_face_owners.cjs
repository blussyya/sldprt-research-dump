'use strict';
const fs=require('fs'),p=require('path'),{createHash}=require('crypto');
const [dataset,reader,manifest]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(reader,'src/parasolid/partition.js')),xt=require(p.join(reader,'src/parasolid/xt.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const memo=new Map(JSON.parse(fs.readFileSync(manifest,'utf8')).rows.map(r=>[r[0],r]));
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

for(const folder of ['test files new','test files original','test files online']){
 const root=p.join(dataset,folder);
 for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(root,rel)),d=sha(raw).slice(0,8);
  if(!memo.has(d)||seen.has(d))continue;
  seen.add(d);
  const all=P.streams(raw),potentials=Object.entries(all).filter(([name])=>name.endsWith('-ResolvedFeatures'));
  if(potentials.length!==1)throw Error('unexpected configuration selection');
  const cfg=potentials[0][0].replace(/^(?:Contents\/)?(Config-\d+)-ResolvedFeatures$/,'$1-FeatureBodies/LocalBodies');
  const buf=Buffer.from(all[cfg]),records=memo.get(d).at(-1),parts=[];
  for(let g=buf.indexOf(Buffer.from(P.GUID));g>=4;g=buf.indexOf(Buffer.from(P.GUID),g+1)){
    const end=g+buf.readUInt32LE(g-4);
    const q=P.sections(buf.subarray(0,end),g-4);
    if(q.error||q.out.length!==1)continue;
    const z=xt.parse(q.out[0].body,true);
    if(z.error||topology(z).errors.length)continue;
    const T=table(z),faces=z.nodes.filter(n=>n.type===14).length;
    parts.push([g-4,end,faces,T]);
    add('closedReplayBodies');
    add('nativeGuidAttributeValues',T.size);
  }
  const proofs=[];
  for(const r of records){
   const occurrences=parts.flatMap(([start,end,n,t])=>r[4].flatMap((f,j)=>(t.get(f)??[]).map(k=>[j,start,end,n,...k])));
   proofs.push([r[0],r[1],r[2],occurrences]);
   add('records');
   add('oneNativeFace',occurrences.filter(q=>q[5]===14).length===1);
   add('otherNativeAttribute',occurrences.some(q=>q[5]!==14));
   add('noNativeOwner',!occurrences.length);
  }
  output.push([d,parts.map(q=>q.slice(0,3)),proofs]);
 }
}
console.log(JSON.stringify({counts,rows:output},null,2));
