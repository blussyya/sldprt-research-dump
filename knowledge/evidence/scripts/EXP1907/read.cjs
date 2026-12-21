'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,S,N,LIST]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S), P=require(R+'/src/parasolid/partition'), X=require(R+'/src/parasolid/xt');
const hash=b=>createHash('sha256').update(b).digest('hex'), I={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const result=[];
for(const q of JSON.parse(fs.readFileSync(LIST))){
 const raw=fs.readFileSync(path.join(N,q.h+'.sldprt')); assert.equal(hash(raw),q.h);
 const a=L.archive(raw);assert.equal(a.code,q.code);
 const scopes=a.names.filter(n=>/^(?:Contents\/)?(?:Partition|Config-\d+-Partition|Config-\d+-FeatureBodies\/LocalBodies)$/i.test(n));
 const primary=scopes.filter(n=>/^(?:Contents\/)?Config-0-Partition$/i.test(n));assert.equal(primary.length,1);
 const src=a.read(primary[0]), p=P.sections(src,0,I);
 assert(!p.error&&p.out.length&&p.out[0].kind==='partition');
 const body=Buffer.from(p.out[0].body), g=X.parse(body,true);
 assert(!g.error&&g.terminated&&g.consumed===g.total&&!g.header.littleEndian);
 const world=g.nodes.filter(k=>k.type===101), B=g.nodes.filter(k=>k.type===12);
 assert.equal(world.length,1);
 const root=world[0].values.body;
 assert(B.length===0?root===0:B.some(k=>k.index===root),JSON.stringify([q.h,q.code,B.length,root]));
 const cfg={};
 for(const k of ['CMgrHdr2','CMgr','ModelStamps']){
    const key=a.names.filter(n=>n.replace(/^Contents\//i,'')===k);
    assert.equal(key.length,1);const b=a.read(key[0]); cfg[k]=[hash(b),b.toString('base64')];
 }
 result.push({...q,scopes:scopes.map(n=>n.replace(/^Contents\//i,'')),cfg,
    streamDigest:hash(src),frameDigest:hash(body),world:world[0].index,bodies:B.length});
}
process.stdout.write(JSON.stringify(result)+'\n');
