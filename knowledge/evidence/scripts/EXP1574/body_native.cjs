'use strict';
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,S,ROOT,MAP]=process.argv.slice(2).map(p=>path.resolve(p));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt'),O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern');
const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
const sha=b=>createHash('sha256').update(b).digest('hex'),codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const I=JSON.parse(fs.readFileSync(MAP)).rows;
const todo=new Set(I.map(r=>r.h)),out=[];
function inspect(q,index,stage,V,controls){
    const by=new Map(V.nodes.map(n=>[n.index,n]));
    const body=L.bodies(V);
    const keys=body.filter(n=>n.atom===q.key&&n.faces>0);
    const identified=(q.nativeRef??[]).flatMap(([bodyId,faceId])=>V.nodes.filter(n=>n.type===14&&(n.values.section_node_id??n.values.node_id??n.index)===faceId).map(n=>{
        const ptr=by.get(n.values.shell)?.values.body??by.get(n.values.front_shell)?.values.body;
        return [bodyId,faceId,ptr??null,keys.some(b=>b.ptr===ptr)];
    }));
    return {index,stage,keys:keys.map(x=>[x.ptr,x.type,x.modifier,x.member]),identified,
            shifted:controls.filter(v=>body.some(b=>b.atom===v&&b.faces>0))};
}
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f))continue;
    const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw);
    if(!todo.delete(h))continue;
    const A=L.archive(raw),ole=Z.isOLE2(raw)?O.read(raw):null;
    const all=ole?ole.entries.filter(e=>e.type===2):Z.readDirectory(raw);
    const safe=/^(?:Contents\/)?(?:Partition|Config-\d+-(?:Partition|ResolvedFeatures))$/i;
    const read=n=>{
        assert(safe.test(n));
        const e=all.find(x=>x.name===n);
        assert(e);
        const b=ole?Buffer.from(ole.stream(e)):z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:e.size});
        if(!ole){assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);}
        return b;
    };
    for(const q of I.filter(r=>r.h===h)){
        const rf=read(A.exact('Config-'+q.cfg+'-ResolvedFeatures'));
        assert.equal(sha(rf),q.digest);
        assert(Array.from({length:q.count},(_,j)=>rf.readUInt32LE(q.start+11+q.width*j)).every(v=>v===q.key));
        const controls=[-4,-2,2,4].map(d=>rf.readUInt32LE(q.start+11+d));
        const name=A.exact('Config-'+q.cfg+'-Partition')??(q.cfg===0?A.exact('Partition'):null);
        const result={h,i:q.i,cfg:q.cfg,start:q.start,key:q.key,owner:q.owner,partition:!!name,states:[]};
        if(name){
            const chain=P.sections(read(name),0,codec);
            assert(!chain.error);
            for(const [i,p]of chain.out.entries()){
                if(p.kind!=='partition')continue;
                const bytes=Buffer.from(p.body), parsed=X.parse(bytes,true);
                assert(!parsed.error&&parsed.terminated&&parsed.consumed===parsed.total);
                result.states.push(inspect(q,i,null,parsed,controls));
                if(chain.out[i+1]?.kind!=='deltas')continue;
                const later=[];
                const check=delta(Buffer.from(chain.out[i+1].body),{bytes,parsed},X,(g,v)=>
                    later.push(inspect(q,i,g.id,{...parsed,nodes:[...v.values()]},controls)));
                assert(!check.error&&!Object.keys(check.mismatch??{}).length);
                result.states.push(...later);
            }
        }
        out.push(result);
    }
}
assert.equal(todo.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.start-b.start)));
