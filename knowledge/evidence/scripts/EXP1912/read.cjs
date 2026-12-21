'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,S,O,N,ROSTER]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S),X=require(R+'/src/parasolid/xt'),P=require(R+'/src/parasolid/partition');
const sha=b=>createHash('sha256').update(b).digest('hex'),codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const bytes=Buffer.alloc(8),mask=(1n<<52n)-1n;
function exact(v){
    bytes.writeDoubleBE(v); const b=bytes.readBigUInt64BE(), e=Number((b>>52n)&2047n);
    assert(Number.isFinite(v));const c=e?((b&mask)|(1n<<52n))<<BigInt(e-1):(b&mask);
    return b>>63n?-c:c;
}
function word(v){bytes.writeDoubleBE(v);return bytes.toString('hex');}
function points(g){
    const by=new Map(g.nodes.map(x=>[x.index,x]));
    const table=g.nodes.filter(n=>n.type===18).flatMap(n=>{
       const p=by.get(n.values.point);
       if(p?.type!==29||p.values.owner!==n.index||!p.values.pvec?.every(Number.isFinite))return [];
       return [p.values.pvec];
    });
    const axis=[0,1,2].map(k=>{
       const xs=table.map(p=>exact(p[k]));
       if(!xs.length)return null;
       let lo=xs[0],hi=xs[0];
       for(const x of xs){if(x<lo)lo=x;if(x>hi)hi=x;}
       return (hi-lo).toString(16);
    });
    return {count:table.length,multisetSHA256:sha(JSON.stringify(table.map(p=>p.map(word)).sort())),extentsSHA256:sha(JSON.stringify(axis))};
}
function geometry(b){
    const f=P.sections(b,0,codec);
    if(f.error||!f.out.length||f.out[0].kind!=='partition')return {refusal:'not complete first ordinary frame'};
    const out=[], rootFrame=f.out[0];
    const bytes=Buffer.from(rootFrame.body), g=X.parse(bytes,true);
    if(g.error||!g.terminated||g.consumed!==g.total||g.header.littleEndian)return {refusal:'not complete big-endian native transmit'};
    const W=g.nodes.filter(n=>n.type===101),B=g.nodes.filter(n=>n.type===12),by=new Map(g.nodes.map(n=>[n.index,n]));
    if(W.length!==1)return {refusal:'not one typed WORLD'};
    const seen=new Set();let cur=W[0].values.body,prev=0,miss=null;
    while(cur){
       const b=by.get(cur);
       if(b?.type!==12||b.values.previous!==prev||seen.has(cur)){miss='unbound world body chain';break;}
       seen.add(cur);prev=cur;cur=b.values.next;
    }
    const rooted=!miss&&seen.size===B.length&&B.every(k=>seen.has(k.index));
    const counts={};
    for(const n of g.nodes)counts[n.name]=(counts[n.name]??0)+1;
    const rads=g.nodes.filter(n=>[31,51,52,53].includes(n.type)&&Number.isFinite(n.values.radius)).map(n=>[n.name,word(n.values.radius)]).sort();
    return {digest:sha(bytes),rooted,bodyTypes:B.map(n=>n.values.body_type).sort(),topCounts:counts,points:points(g),
        radialCount:rads.length,radialSHA256:sha(JSON.stringify(rads)),frameCount:f.out.length};
}
const result=[];
for(const q of JSON.parse(fs.readFileSync(ROSTER))){
 const candidates=q.g==='net'?[path.join(N,q.h+'.sldprt')]:fs.readdirSync(O,{recursive:true}).sort().filter(n=>/\.sldprt$/i.test(n)&&!n.split(path.sep).includes('not-a-part')).map(n=>path.join(O,n));
 let raw;
 for(const n of candidates){const buf=fs.readFileSync(n);if(sha(buf)===q.h){raw=buf;break;}}
 assert(raw);
 const a=L.archive(raw);assert.equal(a.code,q.c);
 const configs=[];
 for(const id of q.activeCandidateIds){
    const f=a.names.filter(n=>new RegExp('^(?:Contents/)?Config-'+id+'-Partition$','i').test(n));
    const local=a.names.some(n=>new RegExp('^(?:Contents/)?Config-'+id+'-FeatureBodies/LocalBodies$','i').test(n));
    if(f.length!==1){configs.push({id,refusal:f.length?'nonunique ordinary source':'missing ordinary source',hasLocal:local});continue;}
    const b=a.read(f[0]), g=geometry(b);
    configs.push({id,streamDigest:sha(b),hasLocal:local,...g});
 }
 result.push({h:q.h,group:q.g,code:q.c,selected:q.active.id,configs});
}
console.log(JSON.stringify(result));
