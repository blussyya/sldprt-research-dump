'use strict';
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader]=process.argv.slice(2).map(x=>path.resolve(x));
const xt=require(path.join(reader,'src/parasolid/xt.js'));
const {sections,streams}=require(path.join(reader,'src/parasolid/partition.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const {topology}=require(path.join(reader,'src/parasolid/topology.js'));
const DECL=Buffer.from('ffff01000e00756e697175654964496e666f5f63','hex');
const add=(o,k,n=1)=>{o[k]=(o[k]??0)+n;};
function tables(b){
 const a=b.indexOf(DECL);if(a<16||b.indexOf(DECL,a+1)!==-1)return null;
 let at=a-8, commonTag=null, stamp=null;const groups=[];
 for(let g=0;g<2;g++){
  if(at+4>b.length)return null;
  const n=b.readUInt32LE(at);if(!n||n>10000)return null;
  at+=4;const role=[],ord=new Set();
  for(let j=0;j<n;j++){
   const t=at+4;
   if(t+2>b.length)return null;
   const word=b.readUInt16LE(t),inline=!g&&!j;
   if(inline){if(t!==a||word!==65535)return null;}
   else if(word<0x8000||word===65535||commonTag!==null&&word!==commonTag)return null;
   if(!inline)commonTag=word;
   const p=t+(inline?DECL.length:2);
   if(p+20>b.length)return null;
   const gid=b.readUInt32LE(at),x=b.readUInt32LE(p),id=b.readUInt32LE(p+8);
   const key=b.subarray(p+4,p+8).toString('hex')+b.subarray(p+12,p+20).toString('hex');
   if(stamp===null)stamp=key;
   if(key!==stamp||ord.has(x)||x>=n)return null;
   role.push([gid,id,p+8]);ord.add(x);at=p+20;
  }
  groups.push(role);
 }
 if(new Set(groups.flatMap(a=>a.map(x=>x[0]))).size!==groups[0].length+groups[1].length)return null;
 return {groups,tableStart:a-8,end:at};
}
function compare(nodes,groups,key){
 return [14,16].map((type,i)=>{
  const v=nodes.filter(n=>n.type===type),Id=new Set(v.map(x=>x.values[key]??x.values.node_id));
  const target=groups[i].map(x=>x[1]);
  const hit=target.filter(k=>Id.has(k)).length;
  return [target.length,Id.size,hit,hit===target.length&&Id.size===target.length&&v.length===Id.size&&new Set(target).size===target.length];
 });
}
const seen=new Set(), counts={}, rows=[];
for(const dir of ['test files new','test files original','test files online']){
 const base=path.join(root,dir);
 for(const rel of fs.readdirSync(base,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.split(path.sep).includes('not-a-part'))continue;
  const bytes=fs.readFileSync(path.join(base,rel)),sha=createHash('sha256').update(bytes).digest('hex');
  if(seen.has(sha))continue;seen.add(sha);
  const m=path.join(maps,sha+'.json.gz');if(!fs.existsSync(m))continue;
  const ix=JSON.parse(z.gunzipSync(fs.readFileSync(m)));
  const picks=ix.streams.filter(s=>s.type==='Config-N-DownstreamIdData');
  if(!picks.length)continue;
  const all=streams(bytes);
  for(const s of picks){
   add(counts,'downstreamStreams');
   const r=tables(Buffer.from(all[s.name]));
   if(!r){add(counts,'withoutBoundedIDTables');continue;}
   add(counts,'boundedIDTables');
   const chosen=s.name.replace(/DownstreamIdData$/i,'Partition');
   const parts=ix.streams.filter(x=>x.type==='Config-N-Partition');
   const traces=[],pool=[new Set(),new Set()];
   let known=false, exactOther=false, exactOtherAlias=false, exactEarlier=false, exactAlias=false, comparedEarlier=0;
   const record=(which,stage,nodes)=>{
    const same=which.name===chosen;
    const own=compare(nodes,r.groups,'node_id'), alias=compare(nodes,r.groups,'section_node_id');
    const full=own.every(x=>x[3]),other=alias.every(x=>x[3]);
    if(same&&!stage){
     known=full;add(counts,'exactFinalIds',Number(full));
     if(other&&!full)add(counts,'exactFinalAliasOnly');
    }
    if(same&&stage){comparedEarlier++;exactEarlier||=full;exactAlias||=other;}
    if(!same){exactOther||=full;exactOtherAlias||=other;}
    if(same)for(const node of nodes){
      if(node.type===14||node.type===16)pool[node.type===14?0:1].add(node.values.node_id);
    }
    traces.push([which.id,same,stage?.id??null,own,alias,Boolean(stage?.header[4])]);
   };
   for(const x of parts){
    const raw=all[x.name];if(!raw)continue;
    const frames=sections(raw,0).out, b=frames.findIndex(f=>f.kind==='partition');
    const base=frames[b];if(!base)continue;
    const live={bytes:Buffer.from(base.body),parsed:xt.parse(base.body,true)};
    if(live.parsed.error){add(counts,'baseParseFailure');continue;}
    if(!topology(live.parsed).errors.length)record(x,null,live.parsed.nodes);
    const changes=frames[b+1];
    if(changes?.kind!=='deltas')continue;
    const dt=delta(Buffer.from(changes.body),live,xt,(stage,state)=>{
      const nodes=[...state.values()];
      if(!topology({...live.parsed,nodes}).errors.length)record(x,stage,nodes);
    });
    if(dt.error||Object.keys(dt.mismatch??{}).length)add(counts,'deltaStopped');
   }
   add(counts,'sameConfigHistoryStates',comparedEarlier);
   add(counts,'otherConfigStates',traces.filter(x=>!x[1]).length);
   add(counts,'withMatchingHistoryIds',Number(exactEarlier));
   add(counts,'withMatchingHistoryAliasIds',Number(exactAlias));
   add(counts,'withMatchingOtherConfigIds',Number(exactOther));
   add(counts,'withMatchingOtherConfigAliasIds',Number(exactOtherAlias));
   if(!known){add(counts,'unmatchedFinalRows');add(counts,'notFinalButMatchingHistoryIds',Number(exactEarlier||exactAlias));}
   const union=r.groups.map((a,j)=>a.filter(([,v])=>pool[j].has(v)).length);
   rows.push([sha.slice(0,8),s.id,ix.version,r.tableStart,r.groups.map(a=>a.length),union,traces]);
  }
 }
}
console.log(JSON.stringify({counts,rows:rows.sort()},null,2));
