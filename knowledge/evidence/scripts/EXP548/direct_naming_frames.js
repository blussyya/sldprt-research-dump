'use strict';

// EXP-548. Read the framed records that precede textual topology names.
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const zlib=require('node:zlib');
const [root,maps,reader]=process.argv.slice(2).map(x=>path.resolve(x));
const D=require(path.join(reader,'src/display'));
const P=require(path.join(reader,'src/parasolid/partition'));
const {build}=require(path.join(reader,'src/brep/native'));
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const WIDE=Buffer.from('fffeff','hex');
const TABLE_END=Buffer.from('01000000ffffffff','hex');
const ROOT=/^(?:mo|sg|su)[A-Za-z0-9_]+_c,-?\d+,/;
const counts={},rows=[],bodies=[],seen=new Set();
const inc=(o,k,n=1)=>o[k]=(o[k]||0)+n;

function cstring(b,p,stop){
  if(p+4>stop||!b.subarray(p,p+3).equals(WIDE))return;
  const start=p+3;
  let a=start+1,n=b[start];
  if(n===255){
    if(a+2>stop)return;
    n=b.readUInt16LE(a);a+=2;
    if(n===65535){
      if(a+4>stop)return;
      n=b.readUInt32LE(a);a+=4;
    }
  }
  const z=a+2*n;
  if(z>stop||n<5||n>150000)return;
  const text=b.toString('utf16le',a,z);
  if(!ROOT.test(text)||!text.endsWith(', \n'))return;
  return z;
}

function framed(b,p,start,w,metadataEnd){
  const a=p-w;
  if(a<start||b.readUInt32LE(p-4)!==0)return;
  if(w===20){
    if(a!==metadataEnd||b.readUInt32LE(a+8)>1)return;
    return [a,b.readUInt32LE(a+12),b.readDoubleLE(a),b.readUInt32LE(a+8)];
  }
  if(a<start+8||!b.subarray(a-8,a).equals(TABLE_END))return;
  if(w===22&&b.readUInt32LE(a+10)!==0)return;
  if(w===30&&(b.readUInt32LE(a+10)!==1||b.readInt32LE(a+14)!==-1||
              ![1,2].includes(b.readUInt32LE(a+18))))return;
  return [a,b.readUInt32LE(p-8),null,null];
}

const files=fs.readdirSync(root,{recursive:true}).filter(x=>/\.sldprt$/i.test(x)&&!x.split(path.sep).includes('not-a-part')).sort();
for(const file of files){
  const b=fs.readFileSync(path.join(root,file)),sha=hash(b),d=sha.slice(0,8);
  if(seen.has(sha))continue;
  seen.add(sha);
  const m=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps,sha+'.json.gz'))));
  if(m.version<12000)continue;
  const candidates=m.streams.filter(s=>s.type==='DisplayLists'&&s.spans.some(a=>a[2]==='displayGeometry'));
  if(!candidates.length)continue;
  const all=P.streams(b);
  const selected=candidates.filter(s=>{
    const data=all[s.name];
    if(!data)return false;
    for(let q=data.indexOf(WIDE);q>=0;q=data.indexOf(WIDE,q+3))
      if(cstring(data,q,data.length)!==undefined)return true;
    return false;
  });
  if(!selected.length)continue;
  let native=null;
  try{native=build(P.readBody(b).parsed);}catch(e){}
  const edges=new Map();
  const group=new Map(),plusGroup=new Map();
  if(native)for(const f of native.faces){
    const ids=new Set(f.loops.flatMap(x=>x.coedges.map(c=>native.edges.get(c.edge)?.displayId)).filter(Number.isInteger));
    for(const id of ids){if(!edges.has(id))edges.set(id,new Set());edges.get(id).add(f);}
  }
  for(const s of selected){
    const data=all[s.name];
    if(!data)continue;
    const result=D.extractDisplayLists(data,false).faces;
    for(const [j,f] of result.entries()){
      const M=f.metadata;
      if(!M)continue;
      const start=M.end,stop=result[j+1]?.offset??data.length;
      const block=data.subarray(start,stop);
      for(let scan=block.indexOf(WIDE);scan>=0;scan=block.indexOf(WIDE,scan+3)){
        const p=start+scan;
        const end=cstring(data,p,stop);
        if(end===undefined)continue;
        const options=[20,22,30].map(w=>[w,framed(data,p,start,w,M.end)]).filter(x=>x[1]);
        if(options.length!==1)continue;
        const [w,[a,v,x,flag]]=options[0];
        const g=counts[w]??(counts[w]={});
        inc(g,'frames');
        inc(g,'matchesMetadataId',Number(v===M.rawId));
        inc(g,'matchesMetadataIdPlusOne',Number(v===M.rawId+1));
        inc(g,'metadataIdNonzero',Number(M.rawId!==0));
        inc(g,'shiftedMarker',Number(Boolean(cstring(data,p+2,stop))));
        const labs=[...new Set(f.edgeAnnotations.map(e=>e.id).filter(id=>edges.has(id)))];
        let owner=null;
        if(labs.length>=2){
          const pool=[...edges.get(labs[0])].filter(f=>labs.every(e=>edges.get(e).has(f)));
          if(pool.length===1)owner=pool[0];
        }
        if(owner){
          inc(g,'edgeOwned');
          inc(g,'matchesIndependentOwner',Number(v===owner.displayId));
          inc(g,'matchesIndependentOwnerPlusOne',Number(v===owner.displayId+1));
          inc(g,'metadataMatchesIndependentOwner',Number(M.rawId===owner.displayId));
          if(w===20&&owner.body){
            for(const [map,value] of [[group,v],[plusGroup,flag]]){
              if(!map.has(owner.body))map.set(owner.body,new Set());
              map.get(owner.body).add(value);
            }
          }
        }
        if(w===20){
          inc(g,'firstF64Finite',Number(Number.isFinite(x)));
          inc(g,'firstF64Zero',Number(x===0));
        }
        rows.push([d,s.id,m.version,a,p,end,w,v===M.rawId,Boolean(owner),owner?.displayId===v]);
        scan=end-start-3;
      }
    }
  }
  if(group.size>=2){
    const sets=[...group.values()];
    const flags=[...plusGroup.values()];
    bodies.push([d,group.size,Math.max(...sets.map(z=>z.size)),new Set(sets.flatMap(z=>[...z])).size,
                 Math.max(...flags.map(z=>z.size)),new Set(flags.flatMap(z=>[...z])).size]);
  }
}
rows.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[3]-b[3]);
console.log(JSON.stringify({counts,multiBodyCases:bodies,rows},null,2));
