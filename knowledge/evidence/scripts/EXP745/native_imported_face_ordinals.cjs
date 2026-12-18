'use strict';
const fs=require('node:fs'),p=require('node:path'),{createHash}=require('node:crypto');
const [root,reader,list]=process.argv.slice(2).map(d=>p.resolve(d));
const P=require(p.join(reader,'src/parasolid/partition.js')),xt=require(p.join(reader,'src/parasolid/xt.js'));
const want=new Map();
for(const q of JSON.parse(fs.readFileSync(list,'utf8')).rows){
 const rows=want.get(q[0])??[]; rows.push(q); want.set(q[0],rows);
}
const seen=new Set(),result=[];
const eligible=new Set(['03764871','ef1d5cfe','a4ecc6f5']);
for(const folder of ['test files new','test files original','test files online']){
 const d=p.join(root,folder);
 for(const f of fs.readdirSync(d,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(d,f)),id=createHash('sha256').update(bytes).digest('hex');
  if(seen.has(id)||!want.has(id)||!eligible.has(id.slice(0,8)))continue;seen.add(id);
  const all=P.streams(bytes);
  for(const [,name,local,parts,refs] of want.get(id)){
   const l=Buffer.from(all[local]),body=new Map();
   for(const [a,z] of parts){
    const stream=P.sections(l.subarray(0,z),a).out;
    if(stream.length!==1)throw Error('expected one native partition');
    const G=xt.parse(stream[0].body,true),N=new Map(G.nodes.map(q=>[q.index,q]));
    const F=G.nodes.filter(q=>q.type===14), A=new Map();
    for(const n of G.nodes.filter(n=>n.type===81)){
     const def=N.get(n.values.definition),token=N.get(def?.values?.identifier)?.values?.string,
           field=N.get(n.values.fields[2]);
     if(token==='FACE_ID_2001'&&field?.type===82&&Number.isInteger(field.values.values[4])){
      if(A.has(n.values.owner))throw Error('duplicate face id attribute');
      A.set(n.values.owner, field.values.values[4]);
     }
    }
    body.set(a,{N,A,F});
   }
   const C=new Map();
   for(const [a,z,_,o] of refs){
    if(Array.isArray(o[0]))continue;
    const [start,end,faceCount,token,type,pointer,id]=o;
    const g=body.get(start);
    const row=[a,z,type,pointer,id,g.A.get(pointer)??null];
    const s=C.get(start)??[];s.push(row);C.set(start,s);
   }
   result.push([id.slice(0,8),name,[...C].map(([x,list])=>[x,body.get(x).F.length,body.get(x).A.size,list])]);
  }
 }
}
console.log(JSON.stringify({rows:result.sort()},null,2));
