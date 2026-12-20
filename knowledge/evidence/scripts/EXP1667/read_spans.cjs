'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,ROOT,PROOF]=process.argv.slice(2).map(x=>path.resolve(x));
const X=require(R+'/src/parasolid/xt'),P=require(R+'/src/parasolid/partition'),M=require(R+'/src/container/modern'),O=require(R+'/src/container/ole');
const sha=b=>createHash('sha256').update(b).digest('hex');
const fields={
    BODY:'body_type shell region vertex boundary_curve boundary_point res_linear',
    REGION:'body shell type', SHELL:'body edge vertex region',
    EDGE:'owner fin curve tolerance', FIN:'edge other vertex sense',VERTEX:'owner point fin tolerance', POINT:'owner pvec',
    B_CURVE:'owner sense nurbs',NURBS_CURVE:'degree n_vertices vertex_dim n_knots periodic closed rational bspline_vertices knot_mult knots',
    BSPLINE_VERTICES:'vertices',KNOT_MULT:'mult',KNOT_SET:'knots',
    LINE:'owner sense pvec direction',CIRCLE:'owner sense centre normal x_axis radius'
};
const allowed=new Set(Object.entries(fields).flatMap(([kind,list])=>list.split(' ').map(k=>kind+'.'+k)));
const W=new Map();
for(const x of JSON.parse(fs.readFileSync(PROOF)).rows){
    const v=W.get(x.h)??[];v.push(x);W.set(x.h,v);
}
const hits={};const output=[];
const words=x=>Array.isArray(x)?x.flat(Infinity):[x];
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
    const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw),targets=W.get(h);
    if(!targets)continue;
    W.delete(h);
    const o=M.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(e=>e.type===2):M.readDirectory(raw);
    const cache=new Map();
    for(const x of targets){
        const e=all[x.i];assert(/^(?:Contents\/)?Config-\d+-ResolvedFeatures$/.test(e?.name));
        if(!cache.has(x.i)){
            const b=o?Buffer.from(o.stream(e)):z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
            assert(b.length===e.size&&(o||M.crc32(b)===e.crc)&&sha(b)===x.rf);
            cache.set(x.i,b);
        }
        const b=cache.get(x.i);
        assert(x.a+4+b.readUInt32LE(x.a)===x.end);
        const q=P.sections(b.subarray(0,x.end),x.a,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync});
        assert(!q.error&&q.out.length===1);
        const rawXT=Buffer.from(q.out[0].body),t=X.parse(rawXT,true),le=t.header?.littleEndian;
        assert(rawXT.length===x.innerLength&&sha(rawXT)===x.inner&&t.terminated&&!t.error&&t.consumed===t.total);
        assert(t.nodes.every(n=>n.name!=='FACE'));
        const node=new Map(t.nodes.map(n=>[n.index,n]));
        const used=[];
        const d=new DataView(rawXT.buffer,rawXT.byteOffset,rawXT.length);
        const unsupported={};
        for(const span of t.spans){
            const v=words(span.value),p=span.start,end=span.end,kind=span.kind;
            if(!allowed.has(span.label)){
                if(span.node&&['LINE','CIRCLE'].includes(node.get(span.node)?.name))unsupported[span.label]=(unsupported[span.label]??0)+end-p;
                continue;
            }
            assert(node.has(span.node)&&p<end&&end<=rawXT.length);
            if(kind==='p'){
                let j=p;
                for(const source of v){
                    const a=d.getInt16(j,le); j+=2;
                    assert.notEqual(a,0);
                    const k=a>0?a-1:d.getInt16(j,le)*32767-a-1;
                    if(a<0)j+=2;
                    assert.equal(k,source);
                }
                assert.equal(j,end);
            }else{
                const width=({u:1,l:1,c:1,n:2,w:2,d:4,f:8,v:8,h:8,i:8,b:8})[kind];
                assert(width&&p+width*v.length===end);
                for(const [j,x]of v.entries()){
                    const a=p+j*width;
                    const on=width===8?d.getFloat64(a,le):width===4?d.getInt32(a,le):width===2?d.getInt16(a,le):d.getUint8(a);
                    const decoded=width===8&&on===-3.14158e13||width<8&&on===-32764?null:kind==='c'?String.fromCharCode(on):kind==='l'?Boolean(on):on;
                    assert(Object.is(decoded,x));
                }
            }
            used.push([p,end,'wireXT.'+span.label,kind,span.node]);
            hits[span.label]=(hits[span.label]??0)+end-p;
        }
        used.sort((a,b)=>a[0]-b[0]);
        assert(used.every((t,i)=>!i||used[i-1][1]<=t[0]));
        output.push({file:h,stream:x.i,frameAt:x.a,frameEnd:x.end,code:x.c,inner:x.inner,
                     innerLength:x.innerLength,byteOrder:le?'le':'be',fields:used,otherCurveFields:unsupported});
    }
}
assert.equal(W.size,0);
console.log(JSON.stringify({fields:hits,frames:output.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.frameAt-b.frameAt)}));
