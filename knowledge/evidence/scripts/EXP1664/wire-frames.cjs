'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),z=require('node:zlib');
const [R,ROOT]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern'),P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const words=nums=>nums.map(x=>{
    const a=Buffer.alloc(8);a.writeDoubleLE(x,0);return a.toString('hex');
});
const sha=b=>createHash('sha256').update(b).digest('hex'),target='06b5063b';
let count=0;
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
    const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw);
    if(!h.startsWith(target))continue;
    count++;
    const a=M.isOLE2(raw)?O.read(raw):null;
    const all=a?a.entries.filter(e=>e.type===2):M.readDirectory(raw);
    const found=all.filter(e=>/^(?:Contents\/)?Config-0-ResolvedFeatures$/i.test(e.name));
    assert.equal(found.length,1);
    const e=found[0],b=a?Buffer.from(a.stream(e)):z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
    assert(b.length===e.size&&(a||M.crc32(b)===e.crc));
    for(const p of [79754,81768]){
        const end=p+4+b.readUInt32LE(p);
        const s=P.sections(b.subarray(0,end),p,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync});
        assert(!s.error&&s.out.length===1);
        const inner=s.out[0].body,g=X.parse(inner,true);
        assert(!g.error&&g.terminated&&g.consumed===g.total);
        const targets=new Set(['BODY','REGION','SHELL','EDGE','FIN','VERTEX','POINT','LINE','CIRCLE','ELLIPSE','TRIMMED_CURVE','B_CURVE','NURBS_CURVE','KNOT_SET','KNOT_MULT','BSPLINE_VERTICES','B_CURVE_DATA','CURVE_DATA','ATTRIB_CHAIN']);
        console.log(JSON.stringify({h,p,end,rf:sha(b),inner:sha(inner),unresolved:g.unresolved,
            nodes:g.nodes.filter(v=>targets.has(v.name)).map(n=>[n.index,n.name,n.values]),
            exactWords:Object.fromEntries(g.nodes.filter(n=>['POINT','BSPLINE_VERTICES','KNOT_SET'].includes(n.name))
                .map(n=>[n.index,words(n.values.pvec??n.values.vertices??n.values.knots)]))}));
    }
}
assert.equal(count,1);
