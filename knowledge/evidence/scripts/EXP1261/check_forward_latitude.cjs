'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const Z=require('node:zlib');
const {createHash}=require('node:crypto');
const [reader,scripts,modernScripts,file,uArg,vArg]=process.argv.slice(2);
const U=+uArg,V=+vArg,TAU=2*Math.PI,du=TAU/U,dv=Math.PI/V;
const {loadReader}=require(path.resolve(scripts,'native_sphere_core.cjs'));
const api=loadReader(reader),{G}=api;
const nativeSchedules={
    legacy:require(path.resolve(scripts,'native_sphere_core.cjs')),
    modern:require(path.resolve(modernScripts,'modern_sphere_core.cjs'))
};
const D=require(path.resolve(reader,'src/display'));
const raw=fs.readFileSync(file),{S,schema,partition}=api.sphere(raw);
const Y=G.cross(S.a,S.x),mod=(x,n)=>(x%n+n)%n;
const eq=(a,b)=>a.every((x,k)=>Object.is(x,b[k]));
const unsignedEq=(a,b)=>a.every((x,k)=>x===b[k]);
const key=a=>a.join(':');
const hash=b=>createHash('sha256').update(b).digest('hex');
const f32bits=x=>{const b=Buffer.alloc(4);b.writeFloatLE(x);return b.readUInt32LE(0);};
const hex=x=>f32bits(x).toString(16).padStart(8,'0');
function rotations(n,origin,step){
    const dc=Math.cos(step),ds=Math.sin(step);
    let c=Math.cos(origin),s=Math.sin(origin);
    return Array.from({length:n},()=>{
        const pair=[c,s];
        [c,s]=[c*dc-s*ds,s*dc+c*ds];
        return pair;
    });
}
const azimuth=rotations(U,0,du);
const polarNeg=rotations(V+1,Math.PI,-dv);
const polarPos=rotations(V+1,Math.PI,dv);
const forward=rotations(V+1,-Math.PI/2,dv);
const fromNorth=rotations(V+1,Math.PI/2,-dv).reverse();
function scalarAzimuth(angle){return [Math.cos(angle),Math.sin(angle)];}
function directLatitude(j){return [Math.cos(-Math.PI/2+j*dv),Math.sin(-Math.PI/2+j*dv)];}
function compose(ct,st,cv,sv){
    const r=S.r*cv,z=S.r*sv;
    return S.c.map((p,k)=>Math.fround(p+(S.x[k]*ct+Y[k]*st)*r+S.a[k]*z));
}
function angleMode(az,polar){
    return ([u,v])=>compose(...az(Math.max(0,u)),...polar(v));
}
const recurrence=i=>azimuth[i];
const polarFixed=(seq,j)=>[directLatitude(j)[0],seq[j][0]];
const baselines={
    exp1259ScalarOrder:angleMode(i=>scalarAzimuth(i*TAU/U),directLatitude),
    exp1252ScalarStep:angleMode(i=>scalarAzimuth(i*du),directLatitude),
    exp1246SenseRecurrence:api.evaluator(S,U,V),
    exp1250DirectLatitude:angleMode(recurrence,directLatitude),
    exp1250FixedNegative:angleMode(recurrence,j=>polarFixed(polarNeg,j)),
    exp1250FixedPositive:angleMode(recurrence,j=>polarFixed(polarPos,j)),
    forwardLatitudePair:angleMode(recurrence,j=>forward[j]),
    forwardLatitudeSine:angleMode(recurrence,j=>[directLatitude(j)[0],forward[j][1]]),
    forwardLatitudeSineDirectPoles:angleMode(recurrence,j=>j===0||j===V?directLatitude(j):
        [directLatitude(j)[0],forward[j][1]]),
    backwardLatitudeSineDirectPoles:angleMode(recurrence,j=>j===0||j===V?directLatitude(j):
        [directLatitude(j)[0],fromNorth[j][1]])
};
const nativeAddresses=[[-1,0],[-1,V]];
for(let j=1;j<V;j++)for(let i=0;i<U;i++)nativeAddresses.push([i,j]);
function hashPoints(points){
    const b=Buffer.alloc(points.length*12);
    for(let i=0;i<points.length;i++)for(let k=0;k<3;k++)b.writeFloatLE(points[i][k],12*i+4*k);
    return hash(b);
}
const predictions=Object.fromEntries(Object.entries(baselines).map(([n,f])=>[n,new Map(nativeAddresses.map(a=>[key(a),f(a)]))]));

const predictedOrders={};
for(const [name,core] of Object.entries(nativeSchedules)){
    try {
        const actual=core.predict(raw,U,V,core.loadReader(reader));
        predictedOrders[name]={order:actual.model.runs.flat(),indices:actual.indices};
    }catch(e){assert.equal(e.code,'ERR_ASSERTION');predictedOrders[name]={rejected:true};}
}
const {faces}=D.parseSLDPRT(raw,Z.inflateRawSync,Z.inflateSync);
assert.equal(faces.length,1);
const [F]=faces,saved=[];
let maxRadians=0;
for(let index=0;index<F.vertexCount;index++){
    const p=Array.from(F.vertices.slice(index*3,index*3+3)),q=G.sub(p,S.c);
    const x=G.dot(q,S.x),y=G.dot(q,Y),z=G.dot(q,S.a);
    const az=Math.atan2(y,x),polar=Math.atan2(z,Math.hypot(x,y));
    const i=Math.round(az*U/TAU),j=Math.round((polar+Math.PI/2)*V/Math.PI);
    maxRadians=Math.max(maxRadians,Math.abs(polar-(-Math.PI/2+j*dv)));
    if(j!==0&&j!==V)maxRadians=Math.max(maxRadians,Math.abs(az-i*du));
    saved.push({i:j===0||j===V?-1:mod(i,U),j,index,p});
}
assert(maxRadians<1e-5);
const addresses=new Map();
for(const row of saved){
    const k=key([row.i,row.j]);
    if(!addresses.has(k))addresses.set(k,{row,distinct:new Set(),count:0});
    const g=addresses.get(k);
    g.distinct.add(row.p.map(hex).join(':'));
    g.count++;
}
assert.equal(addresses.size,nativeAddresses.length);
const addressDuplicationOutliers=[...addresses.values()].filter(x=>x.distinct.size>1).map(x=>({
    address:[x.row.i,x.row.j],records:x.count,distinctSignedPositionTriples:x.distinct.size
}));

function compare(map){
    const misses=new Map(),counts={matched:0,unsignedMatches:0,exactUniqueAddresses:0,
        maxComponentMetres:0,maxDistanceMetres:0,changedAxes:[0,0,0],byLatitude:{},byAzimuth:{},
        nonzeroAbsolute:{below1e22:0,from1e22To1e18:0,from1e18To1e15:0,atLeast1e15:0},zeroSignOnlyRecords:0,
        otherRecords:0,southPole:0,northPole:0,firstAzimuth:0,lastAzimuth:0,equator:0,otherLatitude:0};
    const hashes=[];
    for(const {i,j,index,p} of saved){
        const h=key([i,j]),q=map.get(h);
        hashes.push(q);
        if(eq(q,p)){counts.matched++;counts.unsignedMatches++;continue;}
        if(unsignedEq(q,p)){counts.unsignedMatches++;counts.zeroSignOnlyRecords++;}
        else counts.otherRecords++;
        const diff=p.map((x,k)=>Math.abs(x-q[k]));
        const max=Math.max(...diff);
        for(let k=0;k<3;k++)counts.changedAxes[k]+=Number(!Object.is(p[k],q[k]));
        counts.maxComponentMetres=Math.max(counts.maxComponentMetres,max);
        counts.maxDistanceMetres=Math.max(counts.maxDistanceMetres,Math.hypot(...diff));
        if(max)counts.nonzeroAbsolute[max<1e-22?'below1e22':max<1e-18?'from1e22To1e18':max<1e-15?'from1e18To1e15':'atLeast1e15']++;
        counts.byLatitude[j]=(counts.byLatitude[j]??0)+1;
        counts.byAzimuth[i]=(counts.byAzimuth[i]??0)+1;
        counts.southPole+=Number(j===0);counts.northPole+=Number(j===V);
        counts.firstAzimuth+=Number(i===0);counts.lastAzimuth+=Number(i===U-1);
        counts.equator+=Number(j*2===V);counts.otherLatitude+=Number(j>0&&j<V&&j*2!==V);
        if(!misses.has(h))misses.set(h,{i,j,records:0,firstIndex:index,examples:[],maxComponentMetres:0});
        const d=misses.get(h);
        d.records++;d.maxComponentMetres=Math.max(max,d.maxComponentMetres);
        const bits=q.map(hex).concat(p.map(hex)).join(':');
        if(!d.examples.some(a=>a.bits===bits))d.examples.push({bits,predicted:q.map(hex),saved:p.map(hex),diffMetres:diff});
    }
    counts.exactUniqueAddresses=addresses.size-misses.size;
    return {counts,nativeUniqueChartSHA256:hashPoints([...map.values()]),positionsAtSavedAddressesSHA256:hashPoints(hashes),
        missedAddresses:[...misses.values()].sort((a,b)=>a.j-b.j||a.i-b.i)};
}
const byMode=Object.fromEntries(Object.entries(predictions).map(([n,m])=>[n,compare(m)]));
const nativeOrders={};
for(const [name,p] of Object.entries(predictedOrders)){
    if(p.rejected){nativeOrders[name]={rejected:true};continue;}
    const {order,indices}=p;
    const exactIndexOrder=indices.length===F.triangleIndices.length&&indices.every((v,i)=>v===F.triangleIndices[i]);
    const matchingAddressSlots=order.filter((v,i)=>i<saved.length&&v[0]===saved[i].i&&v[1]===saved[i].j).length;
    const variants={};
    for(const [kind,map] of Object.entries(predictions)){
        const points=order.map(a=>map.get(key(a)));
        const signedMatches=points.filter((p,i)=>i<saved.length&&eq(p,saved[i].p)).length;
        variants[kind]={signedMatches,sha:hashPoints(points)};
    }
    nativeOrders[name]={rejected:false,predictedRecords:order.length,matchingAddressSlots,exactIndexOrder,variants};
}
console.log(JSON.stringify({sha:hash(raw),schema,partition,grid:[U,V],nativeGeometry:{radiusMetres:S.r,
    centreMetres:S.c,axis:S.a,basisX:S.x,sense:S.sense},reference:{records:saved.length,uniqueChartAddresses:addresses.size,
    maxAddressErrorRadians:maxRadians,addressDuplicationOutliers,signedPositionsSHA256:hashPoints(saved.map(r=>r.p))},
    byMode,nativeOrders},null,2));
