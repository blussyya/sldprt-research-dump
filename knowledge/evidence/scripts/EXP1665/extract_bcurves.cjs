'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,ROOT,PROOF]=process.argv.slice(2).map(x=>path.resolve(x));
const X=require(R+'/src/parasolid/xt'),P=require(R+'/src/parasolid/partition'),M=require(R+'/src/container/modern'),O=require(R+'/src/container/ole');
const sha=b=>createHash('sha256').update(b).digest('hex');
const w=x=>{const b=Buffer.alloc(8);b.writeDoubleLE(x,0);return b.toString('hex');};
const focus=new Map();
for(const r of JSON.parse(fs.readFileSync(PROOF)).rows){
    if(r.curves.length!==1||r.curves[0][1]!=='B_CURVE')continue;
    const q=focus.get(r.h)??[];q.push(r);focus.set(r.h,q);
}
const out=[];
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
    const file=fs.readFileSync(path.join(ROOT,f)),h=sha(file),pick=focus.get(h);
    if(!pick)continue;
    focus.delete(h);
    const a=M.isOLE2(file)?O.read(file):null;
    const entries=a?a.entries.filter(e=>e.type===2):M.readDirectory(file);
    for(const r of pick){
        const v=entries[r.i];
        assert(/^(?:Contents\/)?Config-\d+-ResolvedFeatures$/.test(v?.name));
        const c=Number(v.name.match(/Config-(\d+)/)[1]);
        const b=a?Buffer.from(a.stream(v)):z.inflateRawSync(file.subarray(v.dataStart,v.dataStart+v.compSize),{maxOutputLength:Math.max(1,v.size)});
        assert(b.length===v.size&&(a||M.crc32(b)===v.crc)&&sha(b)===r.rf);
        assert(r.a+4+b.readUInt32LE(r.a)===r.end);
        const s=P.sections(b.subarray(0,r.end),r.a,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync});
        assert(!s.error&&s.out.length===1);
        const native=Buffer.from(s.out[0].body),g=X.parse(native,true);
        assert(native.length===r.innerLength&&sha(native)===r.inner);
        assert(!g.error&&g.terminated&&g.consumed===g.total&&!g.nodes.some(n=>n.name==='FACE'));
        const N=new Map(g.nodes.map(n=>[n.index,n]));
        const e=N.get(r.curves[0][0]),carrier=N.get(e?.values.curve),n=N.get(carrier?.values.nurbs);
        assert(e?.name==='EDGE'&&carrier?.name==='B_CURVE'&&n?.name==='NURBS_CURVE');
        const c3=n.values,bs=N.get(c3.bspline_vertices),km=N.get(c3.knot_mult),k=N.get(c3.knots);
        assert(bs?.name==='BSPLINE_VERTICES'&&km?.name==='KNOT_MULT'&&k?.name==='KNOT_SET');
        const shell=N.get(e.values.owner),body=N.get(shell?.values.body),region=N.get(shell?.values.region);
        const fin=N.get(e.values.fin),back=N.get(fin?.values.other);
        const fs=[fin,back].map(f=>{
            const vertex=N.get(f?.values.vertex),p=N.get(vertex?.values.point);
            return [f?.index??null, f?.values??null, vertex?.index??null, vertex?.values??null,
                                p?.index??null, p?.values?.pvec?.map(w)??null,p?.values?.owner??null];
        });
        out.push({r,config:c,edge:e.values,carrier:carrier.values,spline:c3,
            controls:bs.values.vertices.map(w),knots:k.values.knots.map(w),mult:km.values.mult,
            shells:g.nodes.filter(n=>n.name==='SHELL').length,bodies:g.nodes.filter(n=>n.name==='BODY').length,
            regions:g.nodes.filter(n=>n.name==='REGION').length,edges:g.nodes.filter(n=>n.name==='EDGE').length,
            vertices:g.nodes.filter(n=>n.name==='VERTEX').length,finCount:g.nodes.filter(n=>n.name==='FIN').length,
            shell:shell?.name==='SHELL'?[shell.index,shell.values]:null,
            region:region?.name==='REGION'?[region.index,region.values]:null,
            body:body?.name==='BODY'?[body.index,body.values]:null,finUses:fs});
    }
}
assert.equal(focus.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.r.h.localeCompare(b.r.h)||a.r.a-b.r.a)));
