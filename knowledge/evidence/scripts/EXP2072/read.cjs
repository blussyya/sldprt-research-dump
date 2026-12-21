'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,S,ROOT,D]=process.argv.slice(2).map(x=>path.resolve(x));
const X=require(R+'/src/parasolid/xt'),P=require(R+'/src/parasolid/partition');
const O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern');
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const sha=b=>createHash('sha256').update(b).digest('hex');
const records=JSON.parse(fs.readFileSync(D+'/thin.json')).rows;
const controls=JSON.parse(fs.readFileSync(S+'/EXP875/checked-thickness.json')).map(x=>x.archive);
const targets=new Map(records.map(q=>[q.h,q]).concat(controls.map(q=>[q.file,q])));
function native(A,cfg){
    const ns=A.names.filter(n=>/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.test(n)&&
                      +(n.match(/Config-(\d+)-/i)?.[1]??0)===cfg);
    if(ns.length!==1)return {found:ns.length};
    const b=A.read(ns[0]),r=P.sections(b,0,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync});
    if(r.error)return {found:1,digest:sha(b),framing:false};
    const out=[];
    for(const [j,s] of r.out.entries()){
        if(s.kind!=='partition')continue;
        const q=X.parse(s.body,true);
        if(q.error||!q.terminated||q.consumed!==q.total){out.push({j,complete:false});continue;}
        const N=new Map(q.nodes.map(x=>[x.index,x]));
        const bodies=q.nodes.filter(x=>x.type===12);
        const member={};
        for(const a of q.nodes){
            if(a.type!==81)continue;
            const o=N.get(a.values.owner),d=N.get(a.values.definition),i=N.get(d?.values.identifier);
            if(o?.type!==12||d?.type!==80||i?.type!==79||i.values.string!=='BODY_IN_LIGHTWEIGHT_PERM')continue;
            const values=a.values.fields.flatMap(v=>N.get(v)?.type===82?N.get(v).values.values:[]);
            if(values.length===1)member[o.index]=values[0];
        }
        const statistics={};
        for(const x of bodies){
            const k=String(x.values.body_type)+':'+(member[x.index]??'unmarked');
            statistics[k]=(statistics[k]??0)+1;
        }
        out.push({j,complete:true,frameDigest:sha(s.body),bodyKinds:statistics});
    }
    return {found:1,framing:true,digest:sha(b),out};
}
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
    const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw),r=targets.get(h);
    if(!r)continue;
    targets.delete(h);
    const A=L.archive(raw),o=M.isOLE2(raw)?O.read(raw):null;
    const entries=o?o.entries.filter(x=>x.type===2):M.readDirectory(raw);
    const rf=entries[r.i??r.stream],cfg=+(rf.name.match(/^(?:Contents\/)?Config-(\d+)-ResolvedFeatures$/i)[1]);
    if('cfg'in r)assert.equal(r.cfg,cfg);
    assert.equal(A.code,r.c??r.version);
    const safe=new RegExp('^(?:Contents/)?Config-'+cfg+'(?:-ResolvedFeatures)?$','i');
    const keyword=/^(?:(?:Contents|swXmlContents)\/)?KeyWords(?:__ZLB)?$/i;
    function read(e){
        assert(safe.test(e.name)||keyword.test(e.name));
        if(o)return Buffer.from(o.stream(e));
        const q=z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
        assert.equal(q.length,e.size);assert.equal(M.crc32(q),e.crc);return q;
    }
    const cfgs=entries.filter(x=>new RegExp('^(?:Contents/)?Config-'+cfg+'$','i').test(x.name));
    const keys=entries.filter(x=>keyword.test(x.name));
    if(!('p'in r))assert.equal(entries[r.config],cfgs[0]);
    const b=read(rf);
    if(r.rfDigest)assert.equal(sha(b),r.rfDigest);
    let key=null;
    if(keys.length===1){
        key=read(keys[0]);
        if(/__ZLB$/i.test(keys[0].name)){
            assert.equal(key.subarray(0,16).toString('hex'),'231dd571da8148a2a85898b21b89ef99');
            const end=24+key.readUInt32LE(20);
            assert.equal(end+8,key.length);
            assert.ok(key.subarray(end).every(v=>v===0));
            const p=key.subarray(24,end),n=key.readUInt32LE(16);
            const data=z.inflateSync(p,{info:true,maxOutputLength:16*1024*1024});
            assert.equal(data.engine.bytesWritten,p.length);
            assert.equal(data.buffer.length,n);
            key=data.buffer;
        }
    }
    console.log(JSON.stringify({h,cfg,rf:b.toString('base64'),
        config:cfgs.length===1?read(cfgs[0]).toString('base64'):null,
        keywords:key?.toString('base64')??null,native:native(A,cfg)}));
}
assert.equal(targets.size,0);
