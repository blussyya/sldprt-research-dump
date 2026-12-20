'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),z=require('node:zlib');
const [R,...roots]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern'),P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt'),H=require(R+'/src/container/history');
const targets=new Set(['06b5063b','3a1007ea','30cc9242','77b81e1c','ab35db15','4df87793']);
const sha=b=>createHash('sha256').update(b).digest('hex'),guid=Buffer.from(P.GUID);
const codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync},out=[];
const {delta}=require(path.resolve(roots[0],'knowledge/evidence/scripts/EXP659/delta_with_forks.cjs'));
const allow=/^(?:Contents\/)?(?:History|Header2?|Definition|CMgr(?:Hdr2?)?|ModelStamps|Partition|Default|LocalBodies|Config-\d+(?:-(?:ResolvedFeatures|LWDATA|Partition|Body|ModelHeader|FeatureBodies\/LocalBodies))?)$/;
const cls=['moOriginProfileFeature_c','moProfileFeature_c','mo3DProfileFeature_c','moSketch_c','moSketchSegment_c','moRefPlane_c','moICE_c','moExtrusion_c','moBodyFolder_c','moImportedBody_c','sgSketch','sgLine','sgArc','sgPoint'];
const lit=n=>Buffer.concat([Buffer.from([255,255,1,0,n.length,0]),Buffer.from(n)]);
function describe(raw){
    const p=X.parse(raw,true);
    if(p.error||!p.terminated||p.consumed!==p.total)return null;
    const counts={};
    for(const n of p.nodes)counts[n.type]=(counts[n.type]??0)+1;
    return {bytes:raw.length,body:counts[12]??0,face:counts[14]??0,edge:counts[16]??0,fin:counts[17]??0,bodyTypes:p.nodes.filter(n=>n.type===12).map(n=>n.values.body_type),unresolved:(p.unresolved??[]).length};
}
const hits=(b,key)=>{let o=[];for(let i=b.indexOf(key);i>=0;i=b.indexOf(key,i+1))o.push(i);return o;};
for(const root of roots)for(const f of fs.readdirSync(root,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
    const bytes=fs.readFileSync(path.join(root,f)),h=sha(bytes);
    if(!targets.delete(h.slice(0,8)))continue;
    const ole=Z.isOLE2(bytes)?O.read(bytes):null;
    const all=ole?ole.entries.filter(e=>e.type===2):Z.readDirectory(bytes);
    const used=all.filter(e=>allow.test(e.name)), native={}, streams=[];
    function read(e){
        assert(allow.test(e.name));
        if(ole)return Buffer.from(ole.stream(e));
        const b=z.inflateRawSync(bytes.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(e.size,1)});
        assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;
    }
    const ver=H.saved(all.map(e=>e.name),n=>read(used.find(e=>e.name===n)));
    for(const e of used){
        const b=read(e),short=e.name.split('/').at(-1),sections=[];
        let replay=null;
        if(/^(?:Config-\d+-)?Partition$/.test(short)){
            const q=P.sections(b,0,codec);
            if(!q.error&&q.out[0]?.kind==='partition'&&q.out[1]?.kind==='deltas'){
                const bytes=Buffer.from(q.out[0].body),parsed=X.parse(bytes,true),stages=[];
                const result=delta(Buffer.from(q.out[1].body),{bytes,parsed},X,(g,live)=>{
                    const n=[...live.values()];
                    stages.push([g.id,g.header[4]!==0,n.filter(t=>t.type===12).length,n.filter(t=>t.type===14).length]);
                });
                replay={checked:!result.error&&!Object.keys(result.mismatch??{}).length,stages};
                if(!replay.checked)replay.stages=[];
            }
        }
        if(/^(?:Default|Config-\d+-Body)$/.test(short))native[short]=b;
        for(const i of hits(b,guid)){
            if(i<4||i+b.readUInt32LE(i-4)>b.length)continue;
            const q=P.sections(b.subarray(0,i+b.readUInt32LE(i-4)),i-4,codec);
            if(q.error||q.out.length!==1)continue;
            const s=q.out[0],inner=Buffer.from(s.body);
            sections.push([i-4,s.kind,inner.length,s.kind==='partition'||s.kind==='plain'?describe(inner):null]);
        }
        streams.push({name:e.name,bytes:b.length,sha:sha(b),sections,replay,
            classAt:Object.fromEntries(cls.map(n=>[n,hits(b,lit(n))]).filter(x=>x[1].length)),
            rawMarkers:['PS-mg','TRANSMIT FILE','**END_OF_TRANSMIT**'].map(key=>hits(b,Buffer.from(key)).length)});
    }
    const l=P.legacyBody(native);
    out.push({h,code:ver.version??ver.history.at(-1)?.version,directory:all.length,streams,
        legacy:l?[l.kind,describe(Buffer.from(l.inner))]:null});
}
assert(!targets.size);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h))));

