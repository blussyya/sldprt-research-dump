'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),z=require('node:zlib');
const [R,S,ROOT,IN]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern');
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const T=require(R+'/src/parasolid/topology');
const W=new Map(),out=[];
for(const row of JSON.parse(fs.readFileSync(IN)).rows){
 if(row[0].startsWith('03764871')||row[0].startsWith('ef1d5cfe'))continue;
 if(!W.has(row[0]))W.set(row[0],[]);
 W.get(row[0]).push(row);
}
const hash=x=>createHash('sha256').update(x).digest('hex'),txt=x=>Array.isArray(x)?x.join(''):x;
const codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
function owners(payload,begin,end,kind){
 const N=new Map(payload.nodes.map(x=>[x.index,x])),witness=new Map();
 for(const a of payload.nodes.filter(x=>x.name==='ATTRIBUTE')){
    const d=N.get(a.values.definition),name=txt(N.get(d?.values.identifier)?.values.string),
       v=N.get(a.values.owner);
    if(name!=='SW_INTERNAL_BODY_NAME'||v?.name!=='FACE')continue;
    const loops=[];
    for(let l=v.values.loop;l;l=N.get(l).values.next){
        const L=N.get(l),first=L.values.fin,seen=new Set();
        assert(L.name==='LOOP'&&L.values.face===v.index);
        let j=first;
        do{
            const F=N.get(j),E=N.get(F?.values.edge),G=N.get(F?.values.other);
            assert(F.name==='FIN'&&F.values.loop===l&&!seen.has(j)&&E?.name==='EDGE'&&G?.name==='FIN'&&G.values.other===j&&G.values.edge===E.index);
            seen.add(j);j=F.values.forward;
        }while(j!==first);
        loops.push(seen.size);
    }
    for(const n of a.values.fields){
        const C=N.get(n);
        if(C?.type!==84)continue;
        const x=C.values.values,arr=typeof x==='string'?[x]:Array.from(x??[]);
        for(const key of arr){
            if(typeof key!=='string'||!/^[0-9a-f-]{36}$/i.test(key))continue;
            if(!witness.has(key))witness.set(key,[]);
            witness.get(key).push({begin,end,kind,face:v.index,loops,attribute:a.index,stringNode:C.index});
        }
    }
 }
 return witness;
}
function sections(buf,start,kind){
 const sources=[];
 for(let g=buf.indexOf(Buffer.from(P.GUID));g>=4;g=buf.indexOf(Buffer.from(P.GUID),g+1)){
   const end=g+buf.readUInt32LE(g-4);
   if(end>buf.length)continue;
   const q=P.sections(buf.subarray(0,end),g-4,codec);
   if(q.error||q.out.length!==1||!['partition','plain'].includes(q.out[0].kind))continue;
   const p=X.parse(q.out[0].body,true);
   if(p.error||!p.terminated||p.consumed!==p.total||T.topology(p).errors.length)continue;
   sources.push(owners(p,g-4,end,kind));
 }
 return sources;
}
for(const file of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file)||file.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(ROOT,file)),h=hash(raw),wanted=W.get(h);
 if(!wanted)continue;W.delete(h);
 const A=L.archive(raw),ole=A.ole?O.read(raw):null,dirs=ole?ole.entries.filter(e=>e.type===2):M.readDirectory(raw);
 for(const i of new Set(wanted.map(x=>x[1]))){
    const e=dirs[i],k=e.name.match(/^(?:Contents\/)?(Config-\d+)-ResolvedFeatures$/i);
    assert(k&&A.code===wanted.find(q=>q[1]===i)[2]);
    const [_,cfg]=k,rf=ole?Buffer.from(ole.stream(e)):z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:e.size});
    if(!ole)assert(rf.length===e.size&&M.crc32(rf)===e.crc);
    const family=[['LocalBodies',A.exact(cfg+'-FeatureBodies/LocalBodies')],
                  ['Primary',A.exact(cfg+'-Partition')??(cfg==='Config-0'?A.exact('Partition'):null)]];
    const parts=family.flatMap(([kind,n])=>n?sections(A.read(n),0,kind):[]);
    for(const [_,j,v,q,n,zeros,digest]of wanted){
      if(j!==i)continue;
      const bytes=rf.subarray(q,q+2*n),p=q+2*n+24;
      assert(hash(bytes)===digest&&rf.subarray(p,p+4).equals(Buffer.from('fffeff24','hex')));
      const text=rf.subarray(p+4,p+76).toString('utf16le');
      const matches=parts.flatMap(m=>m.get(text)??[]);
      out.push({h,stream:i,code:v,cfg,q,n,zeros,eligibleSources:parts.length,matches});
    }
 }
}
assert(!W.size);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.stream-b.stream||a.q-b.q)));
