'use strict';
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const {native,classify,prediction} = require('./predict_grid.cjs');
const [reader, fixtures] = process.argv.slice(2);
const G = require(path.resolve(reader,'src/geom/eval'));
const TAU=2*Math.PI, ANGLE_EPS=1e-5, METRE_EPS=1e-8;
const wrap=(a,z)=>a-Math.floor((a-z)/TAU)*TAU;
const unique=i=>i.sort((a,b)=>a-b).filter((v,j,q)=>j===0||v-q[j-1]>ANGLE_EPS);
const digest=b=>createHash('sha256').update(b).digest('hex');
const counts=[];

function observe(file,part,nativeInfo) {
    const {m}=part, c=nativeInfo;
    const f=m.faces.find(x=>x.id===c.id);
    const S=f.surface, Y=G.cross(S.a,S.x);
    const offset=c.bounds.map(a=>Math.max(0,-a[0]));
    const b=fs.readFileSync(file), n=b.readUInt32LE(80);
    assert.equal(b.length,84+50*n);
    const u=[],v=[],X=[];
    let caps=0, nearPole=0, maxSupportMetres=0;
    const span=c.rays[0][1], start=c.startRadians??0;
    const plane=m.faces.filter(e=>e.surface.type==='plane').map(e=>e.surface);
    for(let i=0;i<n;i++){
        const Q=Array.from({length:3},(_,j)=>offset.map((t,k)=>b.readFloatLE(96+50*i+12*j+4*k)/1000-t));
        if (plane.some(e=>Q.every(q=>Math.abs(G.dot(G.sub(q,e.p),e.n))<METRE_EPS))) {
            caps++;
            continue;
        }
        for(const q of Q){
            const p=G.sub(q,S.c??S.p), x=G.dot(p,S.x), y=G.dot(p,Y), z=G.dot(p,S.a), rho=Math.hypot(x,y);
            const a=wrap(Math.atan2(y,x)-start,-ANGLE_EPS);
            const b=wrap(Math.atan2(z,rho-(S.R??0)),-ANGLE_EPS);
            if(rho>METRE_EPS) u.push(a); else nearPole++;
            if (c.family==='sphere') {
                v.push(Math.atan2(z,rho));
                maxSupportMetres=Math.max(maxSupportMetres,Math.abs(Math.hypot(rho,z)-S.r));
            } else if (S.type==='torus') {
                v.push(b);
                if(a>ANGLE_EPS&&a<span-ANGLE_EPS)X.push(b);
                maxSupportMetres=Math.max(maxSupportMetres,Math.abs(Math.hypot(rho-S.R,z)-S.r));
            } else {
                maxSupportMetres=Math.max(maxSupportMetres,Math.abs(rho-(S.r+z*Math.tan(S.angle))));
            }
        }
    }
    assert(maxSupportMetres<METRE_EPS);
    const U=unique(u), fullV=unique(v), innerV=unique(X);
    const nU=U.length-(c.family==='quarter-torus'?1:0);
    const V=c.family==='quarter-torus'?innerV:fullV;
    const nV=V.length-(c.family==='sphere'?1:0);
    const actual=S.type==='cone'?[nU]:[nU,nV];
    const startV=V[0]??0;
    const spanV=c.rays[1]?.[1]??0;
    const uError=Math.max(...U.map((q,i)=>Math.abs(q-i*span/nU)));
    const vError=V.length?Math.max(...V.map((q,i)=>Math.abs(q-startV-i*spanV/nV))):null;
    assert(uError<ANGLE_EPS&&(vError===null||vError<ANGLE_EPS));
    const curved=n-caps;
    const ref={cone:nU,sphere:2*nU*(nV-1),torus:2*nU*nV,'quarter-torus':2*nU*nV+2}[c.family];
    assert.equal(curved,ref);
    return {stl:digest(b),translatedAxes:offset.map(x=>x!==0),facets:n,caps,curved,actual,
        extraMeridianAngles:fullV.length-V.length,axisSingularVisits:nearPole,
        maxSupportMetres,uErrorRadians:uError,vErrorRadians:vError};
}

for(const release of ['SW2011','SW2022']){
    for(const kind of ['C13_cone','C14_sphere','C15_torus','C17_torus_quarter']){
        const dir=path.resolve(fixtures,'test files new',release,kind);
        const bytes=fs.readFileSync(path.join(dir,'model.SLDPRT')),part=native(bytes),c=classify(part.m);
        const result=observe(path.join(dir,'model.STL'),part,c);
        const predicted52=prediction(52,c.diagonal,c.rays,c.rays.length,'old');
        const displayed40=prediction(40,c.diagonal,c.rays,c.rays.length,'old');
        const supported=(formula)=>Array.from({length:105},(_,i)=>i+1).filter(q=>
            prediction(q,c.diagonal,c.rays,c.rays.length,formula).join(',')===result.actual.join(','));
        const groups=c.rays.map(([r,a],i)=>{
            const n=result.actual[i], sag=k=>r*(1-Math.cos(a/(2*k)));
            return [sag(n),sag(n-1)].map(v=>v*c.rays.length/c.diagonal);
        });
        const normalized=[Math.max(...groups.map(v=>v[0])),Math.min(...groups.map(v=>v[1]))];
        counts.push({source:digest(bytes),release,kind,scope:c.family,...result,predicted52,displayed40,
            normalized,oldFits:supported('old'),modernFits:supported('modern')});
    }
}
const train=counts.slice(0,2),held=counts.slice(2);
const fitting=train[0].oldFits.filter(q=>train.every(r=>r.oldFits.includes(q)));
const modernAll=counts[0].modernFits.filter(q=>counts.every(r=>r.modernFits.includes(q)));
assert.deepEqual(fitting,[52]);
assert(held.every(r=>r.predicted52.join(',')===r.actual.join(',')));
const lo=Math.max(...counts.map(r=>r.normalized[0])),hi=Math.min(...counts.map(r=>r.normalized[1]));
const fitModernContinuous=[hi,lo].map(v=>(0.05/v-6)/1.6);
assert(lo<hi&&modernAll.length===0);
console.log(JSON.stringify({oldTrainingPresets:fitting,holdoutTotal:held.length,
    allNormalizedInterval:[lo,hi],allModernPresets:modernAll,allContinuousModernPresets:fitModernContinuous,
    rows:counts},null,2));
