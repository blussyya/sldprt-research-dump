'use strict';

const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const {createHash}=require('node:crypto');
const [reader,root,freeze,scored]=process.argv.slice(2);
const G=require(path.resolve(reader,'src/geom/eval'));
const hash=b=>createHash('sha256').update(b).digest('hex');
const prior=fs.readFileSync(freeze),scores=JSON.parse(fs.readFileSync(scored));
assert.equal(hash(prior),scores.nativeFreezeSha);
const source=new Map(JSON.parse(prior).all.map(f=>[f.sha,f]));
const TOL_MM=2e-5;
const xyz=bytes=>[0,4,8].map(k=>bytes.readFloatLE(k));
const bin=p=>p.toString('hex');
function cut(polygon, axis, bound, keepMore) {
    const n=polygon.length,out=[];
    const inside=p=>keepMore?p[axis]>=bound:p[axis]<=bound;
    for(let i=0;i<n;i++){
        const a=polygon[i],b=polygon[(i+1)%n],inA=inside(a),inB=inside(b);
        if(inA)out.push(a);
        if(inA===inB)continue;
        const t=(bound-a[axis])/(b[axis]-a[axis]);
        out.push(a.map((x,k)=>x+t*(b[k]-x)));
    }
    return out;
}
function polygonArea(poly) {
    return Math.abs(poly.reduce((v,p,i)=>{
        const q=poly[(i+1)%poly.length];
        return v+p[0]*q[1]-q[0]*p[1];
    },0))/2;
}
const proof=[];
for(const file of scores.audit.files){
    const need=file.faces.filter(f=>f.strict.state==='noCornerFacets');
    if(!need.length)continue;
    const native=source.get(file.sha);
    const raw=fs.readFileSync(path.join(root,...native.fixture,'model.STL'));
    assert.equal(hash(raw),file.stl);
    const n=raw.readUInt32LE(80);
    assert.equal(84+50*n,raw.length);
    for(const q of need){
        const face=native.rectangles.find(f=>f.id===q.id);
        const [a,b,,d]=face.raw.map(p=>xyz(Buffer.from(p,'hex')));
        const x=G.sub(b,a),y=G.sub(d,a),lx=G.norm(x),ly=G.norm(y);
        const u=G.mul(x,1/lx),v=G.mul(y,1/ly),normal=G.cross(u,v);
        const area=G.norm(G.cross(x,y));
        const facets=[],vertices=new Map();
        let intersecting=0,clippedArea=0;
        function project(w){ const p=G.sub(w,a); return [G.dot(p,u),G.dot(p,v),G.dot(p,normal)]; }
        const feasible=([s,t,n])=>Math.abs(n)<=TOL_MM&&s>=-TOL_MM&&s<=lx+TOL_MM&&t>=-TOL_MM&&t<=ly+TOL_MM;
        let areaSum=0,maxPlaneResidualMm=0,fartherThanOneNm=0;
        for(let i=0;i<n;i++){
            const offsets=[0,1,2].map(j=>96+50*i+12*j);
            const dat=offsets.map(k=>raw.subarray(k,k+12));
            const pts=dat.map(xyz), st=pts.map(project);
            if(st.every(p=>Math.abs(p[2])<=TOL_MM)) {
                const clipped=polygonArea(cut(cut(cut(cut(st,0,0,true),0,lx,false),1,0,true),1,ly,false));
                if(clipped>1e-12) {intersecting++;clippedArea+=clipped;}
            }
            if(!st.every(feasible))continue;
            facets.push(i);
            for(const [j,k] of dat.entries())vertices.set(bin(k),st[j]);
            areaSum+=0.5*Math.abs(G.dot(G.cross(G.sub(pts[1],pts[0]),G.sub(pts[2],pts[0])),normal));
            for(const p of st){maxPlaneResidualMm=Math.max(maxPlaneResidualMm,Math.abs(p[2]));fartherThanOneNm+=Number(Math.abs(p[2])>1e-6);}
        }
        const onBoundary=p=>Math.min(Math.abs(p[0]),Math.abs(p[1]),Math.abs(p[0]-lx),Math.abs(p[1]-ly))<=TOL_MM;
        const others=[...vertices].filter(([k])=>!face.raw.includes(k));
        const corners=face.raw.filter(k=>vertices.has(k)).length;
        const nearestOtherToMissingCorner=vertices.size?[...face.raw].filter(k=>!vertices.has(k)).map(k=>{
            const p=xyz(Buffer.from(k,'hex'));
            return Math.min(...others.map(([w])=>G.dist(p,xyz(Buffer.from(w,'hex')))));
        }):[];
        proof.push({file:file.sha,fixture:file.id,face:q.id,nativeCornersInCoplanarFacets:corners,
            coplanarInBoundsFacets:facets.length,additionalUniqueVertexRecords:others.length,
            additionalBoundaryRecords:others.filter(([,p])=>onBoundary(p)).length,
            additionalInteriorRecords:others.filter(([,p])=>!onBoundary(p)).length,
            maxPlaneResidualMm,fartherThanOneNm,relativeProjectedAreaDifference:(areaSum-area)/area,
            coplanarIntersectingFacets:intersecting,clippedAreaFraction:clippedArea/area,
            missingCornerResidualsMm:nearestOtherToMissingCorner});
    }
}
console.log(JSON.stringify({frozenNativeSha:hash(prior),toleranceMm:TOL_MM,proof},null,2));
