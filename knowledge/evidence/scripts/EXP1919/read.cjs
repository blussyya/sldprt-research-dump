'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [R,S,DIR,G,ROSTER]=process.argv.slice(2), P=require(path.resolve(R,'src/parasolid/partition')), X=require(path.resolve(R,'src/parasolid/xt'));
const a=require(path.resolve(S,'EXP1284/native_selection.cjs')).library(path.resolve(R),path.resolve(S));
const {delta}=require(path.resolve(S,'EXP659/delta_with_forks.cjs'));
const sha=b=>createHash('sha256').update(b).digest('hex'),codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const parts=d=>fs.readdirSync(d,{recursive:true}).sort().filter(f=>/\.sldprt$/i.test(f)&&!f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'));
const allowed=new Set(JSON.parse(fs.readFileSync(ROSTER)).rows.filter(q=>q.group===G).map(q=>q.h));
assert.equal(allowed.size,G==='original'?217:1000);
const seen=new Set();
delete process.env.DETAIL;
delete process.env.FORK_POST;
for(const f of parts(DIR)){
    const raw=fs.readFileSync(path.join(DIR,f)),h=sha(raw);
    if(seen.has(h)||!allowed.has(h))continue;
    seen.add(h);
    if(G==='net')assert.equal(path.basename(f).toLowerCase(),h+'.sldprt');
    const A=a.archive(raw);if(!A)continue;
    const model=A.exact('ModelStamps'), modelBytes=model?A.read(model):null;
    const head=A.exact('CMgrHdr2'), hb=head?A.read(head):null;
    const manager=A.exact('CMgr'), mb=manager?A.read(manager):null;
    const partitionNames=A.names.filter(n=>/^(?:Contents\/)?(?:Config-\d+-)?Partition$/i.test(n));
    const config=n=>Number(/Config-(\d+)-/i.exec(n)?.[1]??0);
    for(const name of partitionNames){
        const cfg=config(name);
        if(partitionNames.filter(n=>config(n)===cfg).length!==1)continue;
        const b=A.read(name);const sections=P.sections(b,0,codec);if(sections.error)continue;
        for(let j=1;j<sections.out.length;j++){
            const hst=sections.out[j],prev=sections.out[j-1];
            if(hst.kind!=='deltas'||prev.kind!=='partition')continue;
            const d=Buffer.from(hst.body),base=Buffer.from(prev.body),g=X.parse(base,true);
            if(g.error||!g.terminated||g.consumed!==g.total||g.header.littleEndian)continue;
            const ordinals={};
            let ord=0;
            const changes=delta(d,{bytes:base,parsed:g},X,s=>{ordinals[s.id]=++ord;});
            if(changes.error||changes.covered!==d.length||Object.keys(changes.mismatch??{}).length)continue;
            if(!ord)continue;
            const stages=changes.stages.map((x,k)=>{
                const r=new X.Reader(d,true);r.p=x.p;
                assert.equal(r.num('n'),4);
                if(!k)assert.equal(r.byte(),255);
                assert.deepEqual(Array.from({length:5},()=>r.ptr()),[x.id,x.to,x.prev,...x.extra]);
                const at=r.p;
                const raw=[0,4,8,12].map(z=>d.readInt32BE(at+z)).concat(d.readUInt8(at+16),d.readInt32BE(at+17));
                assert.deepEqual(raw,x.header);
                return [at,x.id,x.to,x.prev,...x.extra,...x.header,x.ins??null,x.del??null,x.repl??null,x.word??null,x.live??null];
            });
            console.log(JSON.stringify({h,cfg,code:A.code,j,partDigest:sha(d),native:d.length,
                hb:hb?.toString('base64')??null,mb:mb?.toString('base64')??null,
                model:modelBytes?.length===12?[0,4,8].map(x=>modelBytes.readUInt32LE(x)):null,
                root:changes.root,rootWord:changes.word,stages,ordinals}));
        }
    }
}

assert.equal(seen.size,allowed.size);
