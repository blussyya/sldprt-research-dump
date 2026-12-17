'use strict';
const fs=require('node:fs'),p=require('node:path'),Z=require('node:zlib');
const {createHash}=require('node:crypto');
const [root,maps,source]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(source,'src/parasolid/partition'));
const {parse}=require(p.join(source,'src/parasolid/xt'));
const {build}=require(p.join(source,'src/brep/native'));
const {open}=require('../EXP231/plane_owners');
const {READ}=require('../EXP079/archive');
const H=b=>createHash('sha256').update(b).digest('hex');
const key='moBBoxCenterData_c', stat={}, rows=[], seen=new Set(), unimplemented={}, literal=[];
function prefix(b,a){
 if(a+50>b.length)return null;
 const [x,y,z,d]=[0,1,2,3].map(i=>b.readDoubleLE(a+4+8*i));
 if(b.readUInt32LE(a)!==1||![x,y,z,d].every(Number.isFinite)||(d<0&&d!==-1))return null;
 const n=b.readUInt16LE(a+44), q=a+46+4*n;
 if(n>1024||q+6>b.length)return null;
 const v=Array.from({length:n},(_,i)=>b.readUInt32LE(a+46+4*i));
 const tail=b.readUInt32LE(q);
 let owner=q+4, guid=null;
 if(b.subarray(owner,owner+3).equals(Buffer.from([255,254,255]))){
  const sz=b[owner+3], end=owner+4+2*sz;
  if(end+8>b.length)return null;
  const text=b.subarray(owner+4,end).toString('utf16le');
  if(!/^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(text))return null;
  guid=[owner,end,end+6];owner=end+6;
 }
 const tag=b.readUInt16LE(owner), after=owner+2;
 if(tag===0x7fff||tag===0xffff)return null;
 return {n,q,v,tail,owner,tag,after,guid,xyz:[x,y,z],d};
}
READ[key]=(r,o)=>{
 const a=r.p;
 const t=prefix(r.b,a);
 if(!t)throw Error('bounding-box prefix at '+a);
 o.a=1;o.centre=t.xyz;o.diagonal=t.d;o.prefix=t;
 o.b=[r.b.readUInt32LE(a+36),r.b.readUInt32LE(a+40)];
 r.p=t.owner;
 o.owner=r.object('bbox owner');
};
const kclass=Buffer.concat([Buffer.from([255,255,1,0,key.length,0]),Buffer.from(key)]);
const inc=(k,n=1)=>{stat[k]=(stat[k]??0)+n;};
function bbox(n){
 const types=new Set([...n.faces].map(f=>f.surface.type));
 if(n.bodies.length!==1||n.bodies[0].bodyType!==1||[...types].some(s=>!['plane','cylinder','cone'].includes(s)))return null;
 const z=[...n.vertices.values()].map(v=>v.p);
 for(const e of n.edges.values()){
  const c=e.curve;
  if(c.type==='line'&&e.v&&e.v.every(x=>x!==null))continue;
  if(c.type!=='circle'||e.v!==null)return null;
  const rr=c.n.map(x=>c.r*Math.sqrt(Math.max(0,1-x*x)));
  z.push(c.c.map((x,j)=>x+rr[j]),c.c.map((x,j)=>x-rr[j]));
 }
 if(!z.length)return null;
 const low=[0,1,2].map(i=>Math.min(...z.map(v=>v[i]))), high=[0,1,2].map(i=>Math.max(...z.map(v=>v[i])));
 return [low.map((x,i)=>(x+high[i])/2),Math.hypot(...low.map((x,i)=>high[i]-x)),Math.max(...low.map((x,i)=>high[i]-x))];
}
for(const dir of ['test files new','test files original','test files online']){
 for(const rel of fs.readdirSync(p.join(root,dir),{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(root,dir,rel)), sha=H(bytes);
  if(seen.has(sha))continue;seen.add(sha);
  const map=JSON.parse(Z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
  const rf=map.streams.filter(s=>s.type==='Config-N-ResolvedFeatures');
  if(!rf.length)continue;
  const all=P.streams(bytes);
  let box, nat;
  try{nat=P.extractPrimary(bytes,all);const t=parse(nat.inner,true);if(t.error)throw Error(t.error);box=bbox(build(t));}
  catch{}
  for(const s of rf){
   const b=Buffer.from(all[s.name]);
   try{
    const ar=open(all,s.name);inc('parsed');
    const parent=new Map();
    for(const o of ar.r.objects.values())if(o.bbox&&typeof o.bbox.at==='number')parent.set(o.bbox.index,o);
    const owners=new Set([...ar.r.objects.values()].filter(x=>x.class===key&&x.owner?.ref).map(x=>x.owner.ref));
    for(const o of ar.r.objects.values()){
     if(o.class!==key)continue;
     inc('boxes');
     const linked=ar.r.objects.get(o.owner?.ref)||null, parented=parent.get(o.index)||null;
     if(!linked)inc('unlinkedOwner');
     const direct=parented===linked&&linked!==null;
     inc('directOwner',Number(direct));
     const one=owners.size===1&&linked?.class==='moExtrusion_c'&&linked?.h1?.[1]===101&&direct;
     const cmp=one&&box&&nat.name.toLowerCase()===s.name.replace(/-ResolvedFeatures$/i,'-Partition').toLowerCase();
     inc('oneBossSameConfig',Number(Boolean(cmp)));
     const e=cmp?[Math.hypot(...box[0].map((x,i)=>x-o.centre[i])),Math.abs(box[1]-o.diagonal),Math.abs(box[2]-o.diagonal)]:null;
     if(e){inc('exactCenter',Number(e[0]<1e-9));inc('exactDiag',Number(e[1]<1e-9));inc('maxExtentPass',Number(e[2]<1e-9));}
     const t=o.prefix;
     rows.push([sha,s.id,map.version,o.at,o.end,linked?.class??null,direct,e,t.owner,o.diagonal,t.n]);
     inc('verifiedOwnerTag.'+(t.tag===0?'null':t.tag>=0x8000?'class':'reference'));
     inc('parsedPrefixBegin.'+(b.subarray(o.at,o.at+kclass.length).equals(kclass)?'decl':'ref'));
     literal.push([sha,s.id,map.version,'parsed',o.at,(b.subarray(o.at,o.at+kclass.length).equals(kclass)?o.at+kclass.length:o.at+2),t.q,t.owner,t.after,t.guid]);
    }
   }catch(e){inc('stopped');const msg=String(e.message).split(' at ')[0];unimplemented[msg]=(unimplemented[msg]??0)+1;}
   for(let a=b.indexOf(kclass);a!==-1;a=b.indexOf(kclass,a+1)){
    const start=a+kclass.length;
    inc('literalDefinitions');
    const t=prefix(b,start);
    if(!t){
     inc('unmatchedPrefix');
     literal.push([sha,s.id,map.version,'rejected',a,start]);
     continue;
    }
    inc('literalCount.'+t.n);
    inc('literalSuffixZero',Number(t.tail===0));
     inc('literalCode.'+map.version);
    inc('literalNegativeOne',Number(t.d===-1));
    inc('literalTail.'+(t.tag===0?'null':t.tag>=0x8000?'class':'reference'));
    inc('literalGuid',Number(t.guid!==null));
    inc('literalListNonZero',Number(t.v.some(x=>x!==0)));
    inc('literal32CountDiffers',Number(b.readUInt32LE(start+44)!==t.n));
    const repeated=t.after+8<=b.length&&t.tag!==0&&t.tag===b.readUInt16LE(t.after+6);
    if(b.readUInt32LE(start+44)!==t.n)inc('repeatAt8On32Mismatch',Number(repeated));
    literal.push([sha,s.id,map.version,'declared',a,start,t.q,t.owner,t.after,t.guid]);
   }
  }
 }
}
const ranges=new Map();
for(const r of literal){
 if(r[3]==='rejected')continue;
 const k=[r[0],r[1],r[4]].join(':');
 if(!ranges.has(k))ranges.set(k,r);
}
const data=Buffer.from(JSON.stringify([...ranges.values()].sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[4]-b[4])));
fs.writeFileSync(process.argv[5],Z.gzipSync(data));
console.log(JSON.stringify({stat,unimplemented,rows,rangesSHA256:H(data)},null,2));
