'use strict';
const fs=require('node:fs'),p=require('node:path'),{createHash}=require('node:crypto');
const [root,reader,proof]=process.argv.slice(2).map(d=>p.resolve(d));
const P=require(p.join(reader,'src/parasolid/partition.js')),xt=require(p.join(reader,'src/parasolid/xt.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const K=Buffer.from('7dc39425ad49b2547dc39425ad49b254','hex');
const want=new Map(), result=[], counts={};
const add=(k,n=1)=>counts[k]=(counts[k]??0)+n;
for(const group of JSON.parse(fs.readFileSync(proof,'utf8')).rows){
 const a=want.get(group[0])??[];a.push(group);want.set(group[0],a);
}
for(const folder of ['test files original','test files new','test files online']){
 const d=p.join(root,folder);
 for(const f of fs.readdirSync(d,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(d,f)),id=createHash('sha256').update(bytes).digest('hex').slice(0,8);
  if(!want.has(id))continue;
  const all=P.streams(bytes);
  const names=Object.keys(all).filter(n=>/Config-\d+-ResolvedFeatures$/.test(n));
  if(names.length!==1)throw Error('expected one configuration feature stream');
  const cfg=names[0].match(/(Config-\d+)-ResolvedFeatures$/)[1];
  const b=Buffer.from(all[names[0]]),l=Buffer.from(all[cfg+'-FeatureBodies/LocalBodies']);
  for(const [,stream,code,source,a,z,N,order,rows] of want.get(id)){
   const e=source+4+l.readUInt32LE(source);
   const arm=P.sections(l.subarray(0,e),source).out;
   if(arm.length!==1)throw Error('native partition boundary');
   const G=xt.parse(arm[0].body,true);
   if(G.error||topology(G).errors.length)throw Error('unverified native graph');
   const graph=new Map(G.nodes.map(x=>[x.index,x])),O=new Map(),B=new Map();
   for(const attr of G.nodes.filter(x=>x.type===81)){
    const def=graph.get(attr.values.definition),label=graph.get(def?.values?.identifier)?.values?.string;
    const v=graph.get(attr.values.fields[2]);
    if(label!=='FACE_ID_2001'||v?.type!==82||!Number.isInteger(v.values.values[4]))continue;
    const val=v.values.values[4], ptr=attr.values.owner;
    if(B.has(val)||O.has(ptr))throw Error('ambiguous ordinal');
    O.set(ptr,val);B.set(val,ptr);
   }
   const stage=[];
   for(const [s,g,end,ptr,,ord,[[topo,zero]]] of rows){
    if(O.get(ptr)!==ord||zero||!b.subarray(topo+4,topo+20).equals(K))throw Error('owner or reference signature');
    const face=graph.get(ptr), neighbors=new Set([ptr]),loopCounts=[];
    for(let j=face.values.loop;j;j=graph.get(j).values.next){
     const head=graph.get(j).values.fin;
     let count=0;
     for(let q=head;q;){
      const fin=graph.get(q).values,other=graph.get(fin.other)?.values;
      const otherFace=graph.get(other?.loop)?.values?.face;
      if(otherFace)neighbors.add(otherFace);
      count++;q=fin.forward;if(q===head)break;
     }
     loopCounts.push(count);
    }
    const j=topo+4, stamp=b.readUInt32LE(g-14);
    if(b.subarray(g-24,g-14).some(Boolean)||b.subarray(g-10,g).some(Boolean))
      throw Error('face suffix zeros');
    if(code===16000){
     const q=j+16, countAt=j-12, count=b.readUInt32LE(countAt);
     if(count<2||q+count*2!==g-24||b.readUInt16LE(q))throw Error('short list count');
     const slotValues=Array.from({length:count-1},(_,k)=>b.readUInt16LE(q+2+2*k));
     const live=slotValues.filter(Boolean).length;
     const total=loopCounts.reduce((a,b)=>a+b,0);
     add('shortRows');add('shortWords',slotValues.length);add('nonzeroWords',live);
     add('allFinsPlusOne',live===total+1);
     add('singleLoopPlusOne',loopCounts.includes(live-1));
     add('eitherFinCount',live===total+1||loopCounts.includes(live-1));
     add('geometryWithoutZeroFilter',slotValues.length===total+1);
     add('ownOrdinalsInShortValues',slotValues.filter(x=>x===ord).length);
     add('shiftedCountMatches',[-2,2].filter(x=>b.readUInt32LE(countAt+x)===count).length);
     stage.push([s,g,ptr,stamp,loopCounts,[countAt,q,count,slotValues],[]]);
    }else{
     const targets=[],words=[];
     for(const delta of [18,38,60]){
      const at=j+delta;
      if(b.readUInt16LE(at)!==0x80b3||b.readUInt16LE(at+2)!==0||b.readUInt16LE(at+4)!==0x80b5)
       throw Error('sibling related-face class tags');
      const slot=b.readUInt16LE(at+6), feature=b.readUInt32LE(at+8), second=b.readUInt32LE(at+12);
      const ordinal=b.readUInt32LE(at+16), target=B.get(ordinal);
      if(target===undefined||!neighbors.has(target))throw Error('sibling unrelated ordinal');
      targets.push(target);words.push([at,slot,feature,second,ordinal,target]);
      add('siblingNames');
      add('shiftedSiblingNameMatches',[-2,2].filter(x=>neighbors.has(B.get(b.readUInt32LE(at+16+x)))).length);
     }
     if(j+80!==g-24||b.readUInt16LE(j+58)||new Set(targets).size!==neighbors.size)
      throw Error('incomplete sibling FIN star or suffix');
     add('siblingFullStars');
     stage.push([s,g,ptr,stamp,loopCounts,null,words]);
    }
   }
   result.push([id,stream,code,source,a,z,N,order,stage]);
  }
  want.delete(id);
 }
}
if(want.size)throw Error('missing fixture');
console.log(JSON.stringify({counts,rows:result.sort()},null,2));
