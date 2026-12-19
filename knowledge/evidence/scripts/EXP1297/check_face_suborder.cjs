'use strict';

const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [reader0,root,evidence0,freeze,scored]=process.argv.slice(2);
const reader=path.resolve(reader0),evidence=path.resolve(evidence0);
const G=require(reader+'/src/geom/eval');
const {library}=require(evidence+'/EXP1284/native_selection.cjs');
const {nativeQuad}=require(evidence+'/EXP1045/check_native_quad_tuples.cjs');
const R=library(reader,evidence);
const hash=b=>createHash('sha256').update(b).digest('hex');
const bytes=fs.readFileSync(freeze),proof=JSON.parse(fs.readFileSync(scored));
assert.equal(hash(bytes),proof.nativeFreezeSha);
const sources=new Map(JSON.parse(bytes).all.map(r=>[r.sha,r]));
const TEMPLATE=[[2,3,1],[1,3,0]]; // Local pair from EXP-1049. No global face-order rule here.
const vertex=k=>{const b=Buffer.from(k,'hex');return [0,4,8].map(i=>b.readFloatLE(i));};
const rotate=t=>{const i=t.indexOf(Math.min(...t));return [...t.slice(i),...t.slice(0,i)].join(':');};
const rows=[],totals={};
for(const file of proof.audit.files){
    const matched=file.faces.filter(r=>r.strict.state==='exactCornerPair');
    if(!matched.length)continue;
    const frozen=sources.get(file.sha);
    const doc=fs.readFileSync(path.join(root,...frozen.fixture,'model.SLDPRT'));
    assert.equal(hash(doc),file.sha);
    const arc=R.archive(doc),sel=R.select(arc,null);
    const {M}=R.graphSections(R.sourceRows(arc,sel,false).get(sel.selected),'native');
    const native=new Map(M.faces.map(f=>[f.id,f]));
    const raw=fs.readFileSync(path.join(root,...frozen.fixture,'model.STL'));
    assert.equal(hash(raw),file.stl);
    const n=raw.readUInt32LE(80);
    assert.equal(raw.length,84+50*n);
    const facets=Array.from({length:n},(_,i)=>Array.from({length:3},(_,j)=>raw.subarray(96+50*i+12*j,108+50*i+12*j).toString('hex')));
    for(const r of matched){
        const source=frozen.rectangles.find(q=>q.id===r.id);
        const q=nativeQuad(M,native.get(r.id));
        assert(q);
        const encoded=q.points.map(p=>{
            const w=Buffer.alloc(12);
            p.forEach((v,k)=>w.writeFloatLE(1000*v,4*k));
            return w.toString('hex');
        });
        assert.deepEqual(encoded,source.raw);
        const observed=facets.map(t=>t.map(k=>encoded.indexOf(k))).filter(t=>t.every(i=>i!==-1));
        assert.equal(observed.length,2);
        const normalDot=observed.map(t=>{
            const [a,b,c]=t.map(i=>vertex(encoded[i]));
            return G.dot(G.cross(G.sub(b,a),G.sub(c,a)),q.n);
        });
        const expectedOutward=q.winding?TEMPLATE:TEMPLATE.map(([a,b,c])=>[a,c,b]);
        const exactFixed=JSON.stringify(observed)===JSON.stringify(TEMPLATE);
        const exactNativeWinding=JSON.stringify(observed)===JSON.stringify(expectedOutward);
        const exactIfCyclic=JSON.stringify(observed.map(rotate))===JSON.stringify(expectedOutward.map(rotate));
        const unorderedOriented=JSON.stringify(observed.map(rotate).sort())===JSON.stringify(expectedOutward.map(rotate).sort());
        const outcome={bothNativeOutward:normalDot.every(x=>x>0),exactFixed,exactNativeWinding,exactIfCyclic,
            unorderedOriented,flippedByNativeRule:!q.winding};
        rows.push({part:file.sha,face:r.id,prior:file.priorCompletePayload,writer:file.writer,observed,...outcome});
        for(const k of ['all',file.priorCompletePayload?'priorSixFacePayload':'outsidePriorSixFacePayload',`writer${file.writer}`]){
            const bin=totals[k]??={faces:0};bin.faces++;
            for(const [type,b] of Object.entries(outcome))bin[type]=(bin[type]??0)+Number(b);
        }
    }
}
console.log(JSON.stringify({nativeFreezeSha:hash(bytes),totals,rows},null,2));
