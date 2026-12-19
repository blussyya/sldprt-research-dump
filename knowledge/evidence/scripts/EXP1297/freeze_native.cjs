'use strict';

const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const [reader0, root, evidence0, labelsFile] = process.argv.slice(2);
const reader = path.resolve(reader0), evidence = path.resolve(evidence0);
const {hash,library} = require(evidence + '/EXP1284/native_selection.cjs');
const {nativeQuad} = require(evidence + '/EXP1045/check_native_quad_tuples.cjs');
const G = require(reader + '/src/geom/eval');
const {edgePath} = require(reader + '/src/brep/volume');
const {archive,select,sourceRows,graphSections} = library(reader,evidence);
const EPS = 1e-12, CART = 20e-9, TAU = 2*Math.PI;
const proven = fs.readFileSync(evidence + '/EXP1292/pairs-frozen.json');
const v = JSON.parse(proven);
const boxWitness = JSON.parse(fs.readFileSync(evidence + '/EXP1049/checked.json'));
const checkedBox = new Set(boxWitness.records.filter(p=>p.payloadExact).map(p=>p.file));
const labels = fs.readFileSync(labelsFile);
const writer = new Map(Object.entries(JSON.parse(labels).labels).map(([k,v])=>[Number(k),v]));
const add = (x,k)=>{x[k]=(x[k]??0)+1;};

function boundarySamples(m,e) {
    if(!e) return null;
    const b=e.curve.type==='trimmed'?e.curve.basis:e.curve;
    const endpoints=(e.v??[]).map(k=>m.vertices.get(k)?.p);
    if(endpoints.some(p=>!p)) return null;
    if(b.type==='line') return endpoints.length === 2 ? endpoints : null;
    if(b.type!=='circle'&&b.type!=='ellipse') return null;
    let q;
    try { q=edgePath(e,m.vertices); } catch {return null;}
    const {c,t0,t1}=q;
    const lo=Math.min(t0,t1),hi=Math.max(t0,t1);
    if(!Number.isFinite(hi+lo)||hi-lo>TAU+EPS) return null;
    const x=c.x,y=G.cross(c.n,c.x);
    const [rx,ry]=c.type==='circle'?[c.r,c.r]:[c.r1,c.r2];
    if(!(rx>0&&ry>0)) return null;
    if(endpoints.length && [t0,t1].some((t,i)=>G.dist(G.curvePoint(c,t),endpoints[i])>EPS)) return null;
    const ts=[t0,t1];
    for(let i=0;i<3;i++) {
        const angle=Math.atan2(y[i]*ry,x[i]*rx);
        for(let k=Math.ceil((lo-angle)/Math.PI);k<=Math.floor((hi-angle)/Math.PI);k++) ts.push(angle+k*Math.PI);
    }
    return [...endpoints,...ts.map(t=>G.curvePoint(c,t))];
}

function nativeTranslation(m,visible) {
    if(m.bodies.length===0||m.bodies.length!==visible.size||m.faces.some(f=>!visible.has(f.body)))
        return {state:'nonSolidOrMixedBody'};
    if(m.faces.some(f=>!['plane','cylinder','cone'].includes(f.surface.type))) return {state:'unsupportedSurface'};
    const lower=[Infinity,Infinity,Infinity], edges=new Set();
    const scan=p=>p.forEach((x,k)=>{lower[k]=Math.min(lower[k],x);});
    for(const f of m.faces) {
        const cornerEdges=f.loops.flatMap(l=>l.coedges.map(c=>c.edge));
        const isolated=f.loops.map(l=>l.vertex).filter(x=>x!==undefined&&x!==null);
        if(!cornerEdges.length) return {state:'missingTrimBoundary'};
        for(const i of isolated) {
            const p=m.vertices.get(i)?.p;
            if(!p) return {state:'missingTrimVertex'};
            scan(p);
        }
        for(const e of cornerEdges) edges.add(e);
        if(f.surface.type==='cone') {
            const {p,a,r,angle}=f.surface;
            const t=Math.tan(angle);
            if(!t) return {state:'degenerateCone'};
            // Including the whole cone's apex can only lower this bound.
            scan(G.add(p,G.mul(a,-r/t)));
        }
    }
    for(const e of edges) {
        const pts=boundarySamples(m,m.edges.get(e));
        if(!pts) return {state:'unsupportedOrUnresolvedTrim'};
        pts.forEach(scan);
    }
    const maxNegativeMetres=Math.max(0,...lower.map(x=>-x));
    return {state:maxNegativeMetres<=EPS?'sameUnshiftedAndPositiveSpace':'nonzeroNativeNegativeExtent',maxNegativeMetres};
}

function chartRectangle(m,f) {
    if(f.surface.type!=='plane') return ['nonplanar',null];
    if(f.loops.length!==1) return ['notOneLoop',null];
    if(f.loops[0].coedges.length!==4) return ['notFourCoedges',null];
    const quad=nativeQuad(m,f);
    if(!quad) return ['notOrderedStraightQuad',null];
    const {n,x,p}=f.surface, y=G.cross(n,x);
    if(Math.abs(G.dot(n,x))>1e-12||Math.abs(G.norm(y)-1)>1e-12) return ['invalidChartFrame',null];
    if(quad.points.some(P=>Math.abs(G.dot(G.sub(P,p),n))>CART)) return ['notOnChartPlane',null];
    const uv=quad.points.map(P=>[G.dot(G.sub(P,p),x),G.dot(G.sub(P,p),y)]);
    const box=[0,1].map(i=>{const a=uv.map(q=>q[i]);return [Math.min(...a),Math.max(...a)];});
    if(box.some(([lo,hi])=>hi-lo<=2*CART)) return ['chartExtentTooSmall',null];
    const ij=uv.map(q=>q.map((a,k)=>box[k].map(b=>Math.abs(a-b)).findIndex(r=>r<=CART)));
    if(ij.some(q=>q.includes(-1))||new Set(ij.map(q=>q.join(':'))).size!==4||
        ij.some((q,i)=>q.reduce((n,x,k)=>n+Number(x!==ij[(i+1)%4][k]),0)!==1)) return ['notRectangleInSavedChart',null];
    const rising=ij.flatMap(([i,j],k)=>i===j?[k]:[]);
    const falling=ij.flatMap(([i,j],k)=>i!==j?[k]:[]);
    const nAxis=[0,1,2].find(k=>Math.abs(Math.abs(n[k])-1)<=1e-12&&n.every((a,j)=>j===k||Math.abs(a)<=1e-12));
    const raw=quad.points.map(q=>{
        const bytes=Buffer.alloc(12);
        // Native vertices are metres; the paired binary STL writes millimetres.
        q.forEach((e,i)=>bytes.writeFloatLE(1000*e,i*4));
        return bytes.toString('hex');
    });
    if(new Set(raw).size!==4) return ['cornersCollapsedAtFloat32',null];
    const noSignedZero=raw.map(x=>{const w=Buffer.from(x,'hex');for(let i=0;i<12;i+=4)if(w.readUInt32LE(i)===0x80000000)w.writeUInt32LE(0,i);return w.toString('hex');});
    if(new Set(noSignedZero).size!==4) return ['cornersCollapsedAtFloat32',null];
    const role=nAxis===undefined?'obliqueNativePlane':`normal-${'XYZ'[nAxis]}`;
    const maxResidualMetres=Math.max(...uv.flatMap((q,i)=>q.map((a,k)=>Math.abs(a-box[k][ij[i][k]]))));
    return ['chartRectangle',{id:f.id,role,raw,rising,falling,maxResidualMetres}];
}

const all=[];
for(const [scope,dir,sha,sourceBytes,stlBytes,revision,build] of v.records) {
    const doc=fs.readFileSync(path.join(root,scope,dir,'model.SLDPRT'));
    assert.equal(doc.length,sourceBytes); assert.equal(hash(doc),sha);
    const A=archive(doc),S=select(A,null);
    const scene=S.selected===null?null:graphSections(sourceRows(A,S,false).get(S.selected),'native');
    const counts={}, rectangles=[];
    const base={sha,fixture:[scope,dir],sourceCode:A.code,writer:A.writer,predicted:writer.get(A.writer)??null,
        stlBytes,revision,build,priorCompletePayload:checkedBox.has(sha),config:S.selected};
    if(!scene){all.push({...base,native:'unresolved',counts,rectangles});continue;}
    const {M,parsed}=scene,hidden=new Set(parsed.hidden??[]);
    // FACE.body stores a native BODY pointer, not the public body's highest node ID.
    const visible=new Set(parsed.nodes.filter(n=>n.type===12&&n.values.body_type===1&&!hidden.has(n.index)).map(n=>n.index));
    assert.equal(visible.size,M.bodies.filter(b=>b.type==='solid').length);
    for(const f of M.faces) {
        if(!visible.has(f.body)){add(counts,'notSolidOwner');continue;}
        const [kind,r]=chartRectangle(M,f);
        add(counts,kind);
        if(r) rectangles.push(r);
    }
    const translation=nativeTranslation(M,visible);
    all.push({...base,native:'readable',counts,translation,rectangles});
}
assert.equal(all.length,62);
console.log(JSON.stringify({provenanceSha:hash(proven),labelSha:hash(labels),guardMetres:EPS,chartMetres:CART,all},null,2));
