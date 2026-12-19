'use strict';

const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto');
const [reader,modern,file,report]=process.argv.slice(2);
const core=require(path.resolve(modern,'modern_sphere_core.cjs'));
const api=core.loadReader(reader);
const raw=fs.readFileSync(file);
const sha=b=>createHash('sha256').update(b).digest('hex');
const digest=sha(raw);
const rows=fs.readFileSync(report,'utf8').trim().split('\n').map(JSON.parse);
const forced=rows.filter(r=>r.sha===digest&&r.status==='predicted'&&Array.isArray(r.splitCounts));
assert.equal(forced.length,1);
const [U,V]=forced[0].splitCounts,tau=2*Math.PI,dv=Math.PI/V,du=tau/U;
const {S,schema,model,indices}=core.predict(raw,U,V,api);
const Y=api.G.cross(S.a,S.x),mod=(x,n)=>(x%n+n)%n;

function rotations(n,a,h) {
    let c=Math.cos(a),s=Math.sin(a);
    const x=Math.cos(h),y=Math.sin(h);
    return Array.from({length:n},()=>{
        const pair=[c,s];
        [c,s]=[c*x-s*y,s*x+c*y];
        return pair;
    });
}
const az=rotations(U,0,du),lat=rotations(V+1,-Math.PI/2,dv);
let angle=0;
const atPole=Array.from({length:U+1},(_,i)=>{
    const a=i===U?tau:angle;
    angle+=du;
    return [Math.cos(a),Math.sin(a)];
});
function sample(run,k) {
    const [i,j]=run[k];
    let a=az[i];
    if(i<0) {
        const [p,q]=(k===0?run.slice(1,3):k===run.length-1?run.slice(-3,-1):
                            [run[k-1],run[k+1]]).map(v=>v[0]);
        const low=mod(q-p,U)===1?p:q;
        assert(p>=0&&q>=0&&mod(low+1,U)===(low===p?q:p));
        a=atPole[j===V?low+1:low];
    }
    const [c,s]=a,r=Math.cos(-Math.PI/2+j*dv),f=lat[j][1];
    return S.a.map((x,k)=>Math.fround((S.x[k]*c+Y[k]*s)*r+x*f)).map(x=>x===0?0:x);
}
const triples=model.runs.flatMap(run=>run.map((_,i)=>sample(run,i)));
const out=Buffer.alloc(triples.length*12),idx=Buffer.alloc(indices.length*4);
triples.forEach((p,i)=>p.forEach((x,k)=>out.writeFloatLE(x,12*i+4*k)));
indices.forEach((n,i)=>idx.writeUInt32LE(n,4*i));
console.log(JSON.stringify({sha:digest,schema,grid:[U,V],normals:triples.length,triangles:indices.length/3,
    predictedNormalSHA256:sha(out),predictedIndexSHA256:sha(idx)}));
