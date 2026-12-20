'use strict';

const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {inflateRawSync}=require('node:zlib'),{createHash}=require('node:crypto');
const [R,S,ROOT,ROWS,KNOWN]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern'),G=require(R+'/src/geom/eval');
const sha=b=>createHash('sha256').update(b).digest('hex');
const metadata=new Map(JSON.parse(fs.readFileSync(KNOWN)).rows.filter(r=>r.native?.faces&&r.sel.selected!==null).map(r=>[r.h,r]));
const rows=JSON.parse(fs.readFileSync(ROWS)).rows;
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
    if(!meta){for(const r of scope)output.push([h,r[1],r[2],'no selected modern native comparator']);continue;}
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
        const [,i,a,z,owner,stamp,nextOwner,nextStamp,d]=r, same=rfStreams.get(d)??[], own=same.filter(v=>v[0]===c);
        if(same.length!==1||own.length!==1){output.push([h,i,a,'no unique own-config RF stream']);continue;}
        const b=own[0][1],point=k=>[0,8,16].map(j=>b.readDoubleLE(a+k+j));
        const p=point(32), amount=b.readDoubleLE(a+56),a0=match(p);
        const arcs=[];
        for(const e of E){
            let c=e.curve;while(c.type==='trimmed')c=c.basis;
            if(c.type==='circle'){
               const r=G.sub(p,c.c),d=G.dot(r,c.n),distance=Math.hypot(d,G.norm(G.sub(r,G.mul(c.n,d)))-c.r);
               if(distance<=1e-9)arcs.push([e.id,c.r,Math.abs(c.r-amount),distance]);
            }
        }
        const shifted=[-4,-2,2,4].map(k=>match(point(32+k)).length);
        const line=[],shiftedLines=[0,0,0,0];
        for(const e of E){
            let c=e.curve;while(c.type==='trimmed')c=c.basis;
            if(c.type!=='line'||!e.v?.every(v=>v!==null))continue;
            const [u,v]=e.v.map(id=>M.vertices.get(id).p),edgeDelta=G.sub(v,u),len=G.norm(edgeDelta),n=G.unit(edgeDelta);
            const q=G.sub(p,u),along=G.dot(q,n),d=G.norm(G.cross(q,n));
            if(d<=1e-9&&along>=-1e-9&&along<=len+1e-9)line.push([e.id,len,along,d,Math.abs(along-len/2),Math.abs(amount-len)]);
            for(const [j,k] of [-4,-2,2,4].entries()){
                const v=G.sub(point(32+k),u),t=G.dot(v,n);
                if(G.norm(G.cross(v,n))<=1e-9&&t>=-1e-9&&t<=len+1e-9)shiftedLines[j]++;
            }
        }
        output.push([h,i,a,'checked',meta.code,c,a0,arcs,line,shifted,amount,owner,nextOwner,shiftedLines]);
    }
}
assert.equal(targets.size,0);
console.log(JSON.stringify(output.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[2]-b[2])));
