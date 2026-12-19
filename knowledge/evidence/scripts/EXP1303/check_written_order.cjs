'use strict';

const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const {createHash}=require('node:crypto');
const [reader0,root,evidence0,frozen]=process.argv.slice(2);
const reader=path.resolve(reader0),evidence=path.resolve(evidence0);
const G=require(reader+'/src/geom/eval');
const hash=b=>createHash('sha256').update(b).digest('hex');
const source=fs.readFileSync(frozen),data=JSON.parse(source);
const trusted=JSON.parse(execFileSync('xz',['-dc',evidence+'/EXP1292/pair-results.json.xz']));
assert.equal(trusted.frozenPairSha,data.provenanceSha);
const registry=new Map(trusted.verifiedOutputs.map(r=>[r.part,r.hash]));
const TOL=2e-5; // mm
const pair=(a,b)=>a<b?a+':'+b:b+':'+a;
const plain=t=>t.join(':');
const states={};
function order(t){
    const s=t.indexOf(Math.min(...t));
    return t.slice(s).concat(t.slice(0,s)).join(':');
}
const key=a=>a.map(plain).join('/');
const windingSet=a=>a.map(order).sort().join('/');
const unorientedSet=a=>a.map(t=>t.toSorted((x,y)=>x-y).join(':')).sort().join('/');
const add=(x,k,a=1)=>{x[k]=(x[k]??0)+a;};
function zero(b){
    const w=Buffer.from(b,'hex');
    for(let i=0;i<12;i+=4)if(w.readUInt32LE(i)===0x80000000)w.writeUInt32LE(0,i);
    return w.toString('hex');
}
function occurrence(rows,p){
    const a=p.positions[0],v=p.positions.length;
    const normal=p.nativeLoopOutward?p.normal:p.normal.map(x=>-x);
    const within=point=>{
        if(Math.abs(G.dot(G.sub(point,a),normal))>TOL)return false;
        for(let i=0;i<v;i++){
            const start=p.positions[i],end=p.positions[(i+1)%v],edge=G.sub(end,start);
            if(G.dot(G.cross(edge,G.sub(point,start)),normal)<-TOL*G.norm(edge))return false;
        }
        return true;
    };
    const used=[], extras=[];
    let ambiguousCorner=false;
    for(const t of rows){
        const possible=t.pos.map(q=>p.positions.flatMap((r,i)=>G.dist(q,r)<=TOL?[i]:[]));
        ambiguousCorner ||= possible.some(k=>k.length>1);
        if(possible.every(k=>k.length===1)) {
            const tuple=possible.map(k=>k[0]);
            if(new Set(tuple).size===3)used.push({...t,tuple});
        }else if(t.pos.every(within))extras.push(t.idx);
    }
    if(ambiguousCorner)return {state:'ambiguousCorner',used:used.length,extras:extras.length};
    if(extras.length)return {state:'extraInBoundsFacets',used:used.length,extras:extras.length};
    if(used.length!==v-2)return {state:'wrongFacetCount',used:used.length,extras:0};
    if(new Set(used.flatMap(t=>t.tuple)).size!==p.n)return {state:'notAllCorners',used:used.length,extras:0};
    const edges=new Map(), which=new Set();
    for(const t of used){
        const nodes=t.tuple.toSorted((a,b)=>a-b).join(':');
        if(which.has(nodes))return {state:'duplicateTriangle',used:used.length,extras:0};
        which.add(nodes);
        for(let j=0;j<3;j++){
            const k=pair(t.tuple[j],t.tuple[(j+1)%3]);
            edges.set(k,(edges.get(k)??0)+1);
        }
    }
    const hull=new Set(Array.from({length:v},(_,j)=>pair(j,(j+1)%v)));
    if(![...hull].every(k=>edges.get(k)===1) || ![...edges].every(([k,n])=>n===(hull.has(k)?1:2)))
        return {state:'edgeOwnershipMismatch',used:used.length,extras:0};
    return {state:'candidate',used};
}
const byShape={},details=[];
for(const f of data.cases){
    assert(registry.has(f.sha));
    for(const p of f.polygons){
        const t=byShape[p.n]??={source:0,gate:0,matched:0};
        t.source++;
        if(f.transport==='sameUnshiftedAndPositiveSpace')t.gate++;
    }
    if(f.transport!=='sameUnshiftedAndPositiveSpace'||!f.polygons.length)continue;
    const buf=fs.readFileSync(path.join(root,...f.fixture,'model.STL'));
    assert.equal(hash(buf),registry.get(f.sha)); const N=buf.readUInt32LE(80);
    assert.equal(buf.length,84+50*N); assert.equal(buf.length,f.stlBytes);
    const tris=Array.from({length:N},(_,idx)=>{
        const start=96+50*idx;
        const pos=Array.from({length:3},(_,j)=>Array.from({length:3},(_,k)=>buf.readFloatLE(start+12*j+4*k)));
        const bits=Array.from({length:3},(_,j)=>buf.subarray(start+12*j,start+12*(j+1)).toString('hex'));
        return {idx,pos,bits};
    });
    const candidates=f.polygons.map(p=>[p,occurrence(tris,p)]),owners=new Map();
    for(const [p,match] of candidates)if(match.state==='candidate')for(const t of match.used)
        owners.set(t.idx,(owners.get(t.idx)??0)+1);
    for(const [p,match] of candidates){
        const status=match.state==='candidate'?(match.used.some(t=>owners.get(t.idx)!==1)?'ambiguousFace':'accepted'):match.state;
        add(states,status);
        const d={part:f.sha,stl:registry.get(f.sha),fixture:[f.fixture[0].split('/').at(-1),f.fixture[1].split('_')[0]],face:p.id,n:p.n,
            code:f.code,status,sourceWinding:p.nativeLoopOutward,faceSenseToken:p.faceSenseToken,analyticSense:p.analyticSense};
        if(status!=='accepted') {details.push({...d,usableRecords:match.used?.length??match.used,extras:match.extras??null});continue;}
        const ts=match.used;
        const t=ts.map(q=>q.tuple);
        const actualOrder=key(t);
        const bits=ts.every(q=>q.bits.every((v,j)=>v===p.bits[q.tuple[j]]));
        const bitsNoZero=ts.every(q=>q.bits.every((v,j)=>zero(v)===zero(p.bits[q.tuple[j]])));
        const allOutward=ts.every(q=>G.dot(G.cross(G.sub(q.pos[1],q.pos[0]),G.sub(q.pos[2],q.pos[0])),p.normal)>0);
        const maxCornerErrorMm=Math.max(...ts.flatMap(q=>q.pos.map((v,j)=>G.dist(v,p.positions[q.tuple[j]]))));
        const fixed=key(p.fixed)===actualOrder;
        const fixedOutward=key(p.nativeLoopOutward?p.fixed:p.fixed.map(([a,b,c])=>[a,c,b]))===actualOrder;
        const fixedOrientedSet=windingSet(p.fixed)===windingSet(t);
        const fixedUnorientedSet=unorientedSet(p.fixed)===unorientedSet(t);
        const picked=p.candidates.filter(c=>key(c.tuples)===actualOrder).map(c=>[c.k,c.sign]);
        const shape=byShape[p.n]; shape.matched++;
        for(const [k,v]of Object.entries({signedCornerBits:bits,zeroNormalizedBits:bitsNoZero,allOutward,
            fixed,fixedAndBits:fixed&&bits,fixedOutward,fixedOrientedSet,fixedUnorientedSet,
            anyAlternating:picked.length>0,anyAlternatingAndBits:picked.length>0&&bits}))add(shape,k,Number(v));
        details.push({...d,observed:t,expected:p.fixed,chosenStartDirection:picked,allOutward,
            fixed,fixedOutward,fixedOrientedSet,fixedUnorientedSet,bits,bitsNoZero,maxCornerErrorMm,
            sequential:ts.every((q,i)=>i===0||q.idx===ts[i-1].idx+1)});
    }
}
console.log(JSON.stringify({sourceSha:hash(source),totalProvenanceParts:data.cases.length,byShape,states,details},null,2));
