'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,S,N,MAN]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const hash=b=>createHash('sha256').update(b).digest('hex');
const codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
function diff(a,b){
    assert.equal(a.length,b.length);
    const r=[];
    for(let i=0;i<a.length;){
        if(a[i]===b[i]){i++;continue;}
        const p=i++;
        while(i<a.length&&a[i]!==b[i])i++;
        r.push([p,i]);
    }
    return r;
}
const out=[];
for(const q of JSON.parse(fs.readFileSync(MAN))){
    assert(q.g==='net'&&q.c===6000&&JSON.stringify(q.activeCandidateIds)==='[1,2]');
    const b=fs.readFileSync(path.join(N,q.h+'.sldprt'));assert.equal(hash(b),q.h);
    const file=L.archive(b);assert.equal(file.code,6000);
    const graphs=q.activeCandidateIds.map(i=>{
        const entries=file.names.filter(k=>new RegExp('^(?:Contents/)?Config-'+i+'-Partition$','i').test(k));
        assert.equal(entries.length,1);
        const raw=file.read(entries[0]), p=P.sections(raw,0,codec);
        assert(!p.error&&p.out.length===2&&p.out[0].kind==='partition'&&p.out[1].kind==='deltas');
        const g=X.parse(Buffer.from(p.out[0].body),true);
        assert(g.terminated&&!g.error&&g.consumed===g.total&&!g.header.littleEndian);
        const blocks=p.out.map((x,k)=>{
            const end=p.out[k+1]?.start??raw.length;
            assert(end===x.start+4+raw.readUInt32LE(x.start));
            return {descriptor:[x.kind,x.start,end,x.body.length,hash(x.body),hash(raw.subarray(x.start,end))],
                     expanded:Buffer.from(x.body),packed:raw.subarray(x.start,end)};
        });
        return {id:i,rawHash:hash(raw),blocks};
    });
    const [a,c]=graphs;
    assert(a.rawHash!==c.rawHash);
    const [b0,b1]=a.blocks,[c0,c1]=c.blocks;
    assert(b0.expanded.equals(c0.expanded)&&b1.expanded.length===c1.expanded.length);
    const differences=diff(b1.expanded,c1.expanded);assert(differences.length>0);
    out.push({h:q.h,code:q.c,checkedIds:q.activeCandidateIds,selectedId:q.active.id,
               rawFirstEqual:b0.packed.equals(c0.packed),bothFirstExpandedEqual:true,
               sources:graphs.map(q=>({id:q.id,rawHash:q.rawHash,frames:q.blocks.map(x=>x.descriptor)})),
               deltaDifferenceRanges:differences,
               changedExpandedDeltaBytes:differences.reduce((n,[x,z])=>n+z-x,0)});
}
assert.equal(out.length,2);
console.log(JSON.stringify(out));
