'use strict';

const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,proof]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'),{build}=require(reader+'/src/brep/native');
const {add,sub,dist,norm,dot}=require(reader+'/src/geom/eval');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const wanted=new Map(),counts={},out=[];
const bump=(k,n=1)=>counts[k]=(counts[k]??0)+n;
for(const r of JSON.parse(fs.readFileSync(proof,'utf8')).rows){
  if(!r.noncardinal)continue;
  if(!wanted.has(r.file))wanted.set(r.file,[]);
  wanted.get(r.file).push(r);
}
const bar=1e-9;
const finite=p=>p.every(Number.isFinite)&&norm(p)<100;
const xyz=(b,a)=>[b.readDoubleLE(a),b.readDoubleLE(a+8),b.readDoubleLE(a+16)];
function pointCheck(m,q){
  if(!finite(q)||norm(q)<=1e-12)return false;
  return m.some(p=>dist(p,q)<=bar);
}
function check(r,b,V){
  const A=[0,24,48].map(j=>xyz(b,r.start+j)),T=xyz(b,r.start+72);
  const F=A[0].map((_,i)=>A.map(u=>u[i]));
  const rot=(R,v)=>R.map(x=>dot(x,v));
  let L=[56,80,104,128].map(j=>xyz(b,r.stringsEnd+j));
  L=L.filter((p,i)=>finite(p)&&norm(p)>1e-12&&L.findIndex(q=>dist(p,q)<=bar)===i);
  const record={file:r.file,stream:r.stream,code:r.code,start:r.start,points:L.length,
                directOrigin:pointCheck(V,T),reversedOrigin:pointCheck(V,T.map(x=>-x)),
                translationShiftControl:pointCheck(V,[T[0]+1e-6,T[1],T[2]]),hits:{}};
  const choices={raw:p=>p,translateOnly:p=>add(p,T),rowPlusTranslation:p=>add(rot(A,p),T),
    columnPlusTranslation:p=>add(rot(F,p),T),rowInverse:p=>rot(F,sub(p,T)),
    columnInverse:p=>rot(A,sub(p,T))};
  for(const [k,f]of Object.entries(choices)){
    const positions=L.map(f);
    const n=positions.filter(q=>pointCheck(V,q)).length;
    const shift=positions.filter(q=>pointCheck(V,[q[0]+1e-6,q[1],q[2]])).length;
    record.hits[k]=[n,shift];
    bump(k,n);bump(k+'Shift',shift);
    bump(k+'Any',+(n>0));bump(k+'All',+(n>0&&n===L.length));
  }
  bump('records');bump('points',L.length);
  bump('directOrigin',+record.directOrigin);bump('reversedOrigin',+record.reversedOrigin);
  bump('translationShiftControl',+record.translationShiftControl);
  out.push(record);
}
for(const fn of fs.readdirSync(root,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(fn)||fn.split(path.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(path.join(root,fn)),h=createHash('sha256').update(raw).digest('hex');
  const group=wanted.get(h);
  if(!group)continue;
  wanted.delete(h);
  const info=JSON.parse(z.gunzipSync(fs.readFileSync(path.join(maps,h+'.json.gz'))));
  const streams=P.streams(raw,codec),scopes=new Map(),bytes=new Map();
  for(const r of group){
    const item=info.streams.find(s=>s.id===r.stream);
    if(!item||!/Config-\d+-ResolvedFeatures$/.test(item.name))throw Error('wrong stream');
    const name=item.name.replace(/-ResolvedFeatures$/,'-Partition');
    if(!scopes.has(name)){
      try{
        const k=streams[name]?name:name.split('/').at(-1);
        const parsed=P.assemble(streams,k,codec,{}).parsed;
        const m=build(parsed);
        scopes.set(name,[...m.vertices.values()].map(x=>x.p));
      }catch{scopes.set(name,[]);}
    }
    const V=scopes.get(name);
    if(!V.length){bump('unreadableNative');continue;}
    if(!bytes.has(r.stream)){
      const pieces=[];
      for(const [a,b,kind,i,offset] of info.spans){
        if(i!==r.stream)continue;
        if(kind==='deflate')pieces.push([0,z.inflateRawSync(raw.subarray(a,b))]);
        if(kind==='stream'||kind==='miniStream')pieces.push([offset,raw.subarray(a,b)]);
      }
      const b=Buffer.concat(pieces.sort((a,v)=>a[0]-v[0]).map(x=>x[1]));
      if(item.n!==b.length)throw Error('incomplete stream');
      bytes.set(r.stream,b);
    }
    check(r,bytes.get(r.stream),V);
  }
  if(!wanted.size)break;
}
if(wanted.size)throw Error('fixture missing');
console.log(JSON.stringify({counts,rows:out.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.start-b.start)}));
