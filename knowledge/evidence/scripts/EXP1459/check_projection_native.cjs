'use strict';

const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {inflateRawSync}=require('node:zlib'),{createHash}=require('node:crypto');
const [R,S,ROOT,ROWS,KNOWN]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern'),G=require(R+'/src/geom/eval');
const sha=b=>createHash('sha256').update(b).digest('hex');
const metadata=new Map(JSON.parse(fs.readFileSync(KNOWN)).rows.filter(r=>r.group==='original'&&r.native?.faces&&r.sel.selected!==null).map(r=>[r.h,r]));
const rows=JSON.parse(fs.readFileSync(ROWS)).records;
const targets=new Map();
for(const row of rows){
    if(!targets.has(row[0]))targets.set(row[0],[]);
    targets.get(row[0]).push(row);
}
const output=[];
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(k=>k==='not-a-part'||k==='.git'))continue;
    const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw),scope=targets.get(h),meta=metadata.get(h);
    if(!scope)continue;
    targets.delete(h);
    if(!meta){for(const r of scope)output.push([h,r[1],r[3],'no selected modern native comparator']);continue;}
    const A=L.archive(raw);
    const safe=/^(?:Contents\/)?(?:Partition|Config-\d+-(?:Partition|FeatureBodies\/LocalBodies))$/i;
    const X={...A,names:A.names.filter(n=>safe.test(n)),read(n){assert(safe.test(n));return A.read(n);}};
    const c=meta.sel.selected;
    const native=L.graphSections(L.sourceRows(X,{ids:[c]},false).get(c),'native');
    assert(native&&native.M.faces.length===meta.native.faces);
    const rf=/^(?:Contents\/)?Config-([0-9]+)-ResolvedFeatures$/i;
    const rfStreams=new Map();
    for(const [name,e] of A.by){
        const m=rf.exec(name);
        if(!m)continue;
        const b=A.ole?Buffer.from(O.read(raw).stream(e)):inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:64*1024*1024});
        if(!A.ole){assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);}
        const d=sha(b);
        if(!rfStreams.has(d))rfStreams.set(d,[]);
        rfStreams.get(d).push([Number(m[1]),b]);
    }
    const M=native.M,V=[...M.vertices.values()],E=[...M.edges.values()];
    function match(p){return V.filter(v=>G.dist(p,v.p)<=1e-9).map(v=>v.id).sort((a,b)=>a-b);}
    for(const r of scope){
        const [,i,code,a,,,d]=r, same=rfStreams.get(d)??[], own=same.filter(v=>v[0]===c);
        if(same.length!==1||own.length!==1){output.push([h,i,a,'no unique own-config RF stream']);continue;}
        const b=own[0][1],q=a-218;
        const point=k=>[0,8,16].map(j=>b.readDoubleLE(q+k+j));
        const p=point(56),v=point(104),a0=match(p),a1=match(v);
        const edge=E.filter(e=>e.v&&(a0.includes(e.v[0])&&a1.includes(e.v[1])||a0.includes(e.v[1])&&a1.includes(e.v[0]))).map(e=>e.id);
        const shifted=[p,v].map(x=>match(G.add(x,[1e-6,0,0])).length);
        const direction=point(194), amount=b.readDoubleLE(q+274);
        const joined=edge.map(k=>{
            const e=M.edges.get(k);let curve=e.curve;
            while(curve.type==='trimmed')curve=curve.basis;
            const delta=G.sub(M.vertices.get(e.v[1]).p,M.vertices.get(e.v[0]).p);
            const projectedError=Math.abs(Math.abs(G.dot(delta,direction))-amount);
            const supportError=curve.type==='line'?Math.max(...[p,v].map(w=>G.norm(G.cross(G.sub(w,curve.p),curve.d)))):null;
            return [k,curve.type,G.norm(delta),amount,projectedError,supportError];
        });
        output.push([h,i,a,'checked',code,c,a0,a1,edge,shifted,joined]);
    }
}
assert.equal(targets.size,0);
console.log(JSON.stringify(output.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[2]-b[2])));
