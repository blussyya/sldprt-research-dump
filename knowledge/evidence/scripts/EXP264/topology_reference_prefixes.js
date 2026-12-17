'use strict';
const fs=require('node:fs'),p=require('node:path'),Z=require('node:zlib');
const {createHash}=require('node:crypto');
const [root,maps,source]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(source,'src/parasolid/partition'));
const {parse}=require(p.join(source,'src/parasolid/xt'));
const names=['moFaceRef_c','moEdgeRef_c','moVertexRef_c'];
const H=b=>createHash('sha256').update(b).digest('hex');
const decl=name=>Buffer.concat([Buffer.from([255,255,1,0,name.length,0]),Buffer.from(name)]);
const stats={}, rows=[], seen=new Set(), ranges=[];
const inc=(k,n=1)=>{stats[k]=(stats[k]??0)+n;};
for(const dir of ['test files new','test files original','test files online']){
 for(const rel of fs.readdirSync(p.join(root,dir),{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(root,dir,rel)), sha=H(bytes);
  if(seen.has(sha))continue;seen.add(sha);
  const map=JSON.parse(Z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
  const all=P.streams(bytes), R=map.streams.filter(s=>s.type==='Config-N-ResolvedFeatures');
  if(!R.length)continue;
  let nat, n;
  try{nat=P.extractPrimary(bytes,all);n=parse(nat.inner,true);if(n.error)n=null;}catch{}
  const ids={14:new Set(),16:new Set(),18:new Set()};
  if(n)for(const v of n.nodes)if(ids[v.type])ids[v.type].add(v.values.node_id);
  for(const s of R){
   const b=Buffer.from(all[s.name]);
   const cfg=nat?.name?.toLowerCase()===s.name.replace(/-ResolvedFeatures$/i,'-Partition').toLowerCase();
   for(let ni=0;ni<names.length;ni++){
    const k=names[ni], m=decl(k), typ=[14,16,18][ni];
    for(let a=b.indexOf(m);a>=0;a=b.indexOf(m,a+1)){
     const z=a+m.length,q=z+38;if(q>b.length)continue;
     const r=b.subarray(z,q);
     const arr=[r.readUInt32LE(0),r.readUInt32LE(4),r.readUInt32LE(8),r[12],r.readUInt16LE(13),r[15],
      r.readUInt32LE(16),r.readUInt16LE(36)];
     const [one,zero,kind,j,j2,j3,value,tail]=arr;
     const equal=r.subarray(20,28).equals(r.subarray(28,36));
     const key0=r.readDoubleLE(20),key1=r.readDoubleLE(28);
     const expectedPair=ni===2?(one===0xffffffff&&zero===0xffffffff):(one===1&&zero===0);
     const sentinel=key0===1e100&&key1===1e100;
     inc(k+'.headerPairMatches',expectedPair);
     inc(k+'.doubleSentinel',sentinel);
     inc(k+'.afterSentinelZero',tail===0);
     inc(k+'.nonzeroWord16',value!==0);
     if(expectedPair&&sentinel&&tail===0)ranges.push([sha,s.id,map.version,k,a,z,q,kind]);
     inc(k+'.declarations');
     inc(k+'.oneZero',one===1&&zero===0);
     inc(k+'.equalKey',equal);
     inc(k+'.kind.'+kind);
     const checked=n&&cfg;
     const rr=checked?[ids[typ].has(value),ids[typ].has(value+1),ids[typ].has(value-1),ids[typ].has(value+10)]:null;
     if(checked){
      inc(k+'.nativeChecks');
      inc(k+'.nativeNonzeroChecks',value!==0);
      inc(k+'.nativeNonzeroMatches',value!==0&&rr[0]);
      inc(k+'.nativePlusOneFromZero',value===0&&rr[1]);
      inc(k+'.nativeIdMatches',rr[0]);
      inc(k+'.nativeIdPlusOne',rr[1]);inc(k+'.nativeIdMinusOne',rr[2]);inc(k+'.nativeIdPlusTen',rr[3]);
     }
     if(!expectedPair||!sentinel||tail!==0)rows.push([sha.slice(0,8),map.version,s.id,k,a,z,kind,
       expectedPair,sentinel,tail===0]);
    }
   }
  }
 }
}
const data=Buffer.from(JSON.stringify(ranges.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[4]-b[4])));
fs.writeFileSync(process.argv[5],Z.gzipSync(data));
console.log(JSON.stringify({stats,exceptions:rows,rangesSHA256:H(data)},null,2));
