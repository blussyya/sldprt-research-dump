'use strict';

const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const [root,reader,scope]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(reader+'/src/parasolid/partition');
const X=require(reader+'/src/parasolid/xt');
const {topology}=require(reader+'/src/parasolid/topology');
const W=new Map(),R=[];
for(const r of JSON.parse(fs.readFileSync(scope)).rows) {
 if (!W.has(r[0])) W.set(r[0],[]);
 W.get(r[0]).push(r);
}

function nativeNames(nodes) {
 const byIndex=new Map(nodes.map(n=>[n.index,n]));
 const names=new Map(), faceNumbers=new Set(), bodyNumbers=new Set();
 const variants=(node)=>[node?.index,node?.values?.node_id,node?.values?.section_node_id]
                         .filter(n=>Number.isSafeInteger(n)&&n>0);
 for (const n of nodes) {
  if (n.type===14) for (const i of variants(n)) faceNumbers.add(i);
  if (n.type===12) for (const i of variants(n)) bodyNumbers.add(i);
  if (n.type!==81 ||
      byIndex.get(byIndex.get(n.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001') continue;
  const f=byIndex.get(n.values.owner), row=byIndex.get(n.values.fields[2])?.values?.values;
  if (f?.type!==14||!row||row.length!==5) continue;
  const key=row[1]+':'+(row[2]>>>0), s=byIndex.get(f.values.shell||f.values.front_shell);
  const b=byIndex.get(s?.values.body);
  if (!names.has(key))names.set(key,[]);
  names.get(key).push({face:variants(f),body:variants(b),word:row[4]});
 }
 return {names,faceNumbers,bodyNumbers};
}

function compare(q,left,right,ordinary) {
 const hits=(L,k)=>[...new Set(L.flatMap(v=>k==='word'?[v[k]]:v[k]))];
 function check(x,y) {
  const ok=typeof x==='number'&&x>0&&x===y;
  return [ok,left.length,right.length,...[left,right].flatMap(R=>
   ['face','body','word'].map(k=>ok&&hits(R,k).includes(x))),
   ok&&ordinary.faceNumbers.has(x),ok&&ordinary.bodyNumbers.has(x)];
 }
 return q[14].map(([j,x,y])=>[j,...check(x,y)]);
}

for (const file of fs.readdirSync(root,{recursive:true}).sort()) {
 if (!/\.sldprt$/i.test(file)||file.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(root,file));
 const sha=crypto.createHash('sha256').update(raw).digest('hex');
 const Q=W.get(sha);
 if(!Q)continue;
 W.delete(sha);
 const all=P.streams(raw);
 const k=Object.keys(all).filter(s=>/(?:^|\/)Config-\d+-Partition$/.test(s));
 if (k.length!==1) {
  R.push([sha,'needs unique same-part configuration',k.length,Q.length]);
  continue;
 }
 try {
  const first=P.sections(all[k[0]],0).out.find(x=>x.kind==='partition');
  if (!first) {
   R.push([sha,'no primary native partition',Q.length]);
   continue;
  }
  const native=X.parse(Buffer.from(first.body),true);
  if (native.error||topology(native).errors.length) {
   R.push([sha,'native topology did not pass',Q.length]);
   continue;
  }
  const L=nativeNames(native.nodes);
  const lookup=(id,sec)=>L.names.get(id+':'+(sec>>>0))??[];
  for (const q of Q) {
   const left=lookup(...q[15]);
   const right=q[16].flatMap(([,id,sec])=>lookup(id,sec));
   R.push([sha,q[1],q[2],q[5],compare(q,left,right,L)]);
  }
 } catch (_) {
  R.push([sha,'native reader did not finish',Q.length]);
 }
}
if (W.size)throw Error('missing fixture hashes: '+W.size);
console.log(JSON.stringify(R.sort((a,b)=>a[0].localeCompare(b[0])||String(a[1]).localeCompare(String(b[1]))||
                                        (a[3]??0)-(b[3]??0))));
