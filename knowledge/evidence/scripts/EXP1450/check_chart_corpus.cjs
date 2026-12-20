'use strict';

const assert=require('node:assert/strict'), fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto');
const [R,S,ORI,NET,PROOF]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const O=require(R+'/src/container/ole'),P=require(R+'/src/parasolid/partition');
const X=require(R+'/src/parasolid/xt'),B=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval');
const hash=b=>createHash('sha256').update(b).digest('hex');
const T=1e-9;
const proof=new Map(JSON.parse(fs.readFileSync(PROOF)).rows.filter(r=>r.native?.faces).map(r=>[r.h,r]));
const shared=new Map(), rows=[], corrections=[];
const supported=new Set(['plane','cylinder','cone','torus','sphere']);

function density(s,p){
    if(s.type==='plane')return [Math.abs(G.dot(G.sub(p,s.p),s.n)),s.n];
    const o=s.c??s.p,v=G.sub(p,o),norm=G.norm(v);
    if(s.type==='sphere')return norm?[Math.abs(norm-s.r),G.mul(v,1/norm)]:null;
    const z=G.dot(v,s.a),d=G.sub(v,G.mul(s.a,z)),r=G.norm(d);
    if(!r)return null;
    const n=G.mul(d,1/r);
    switch(s.type){
    case 'cylinder': return [Math.abs(r-s.r),n];
    case 'torus': {
        const a=G.add(G.mul(n,r-s.R),G.mul(s.a,z));
        const len=G.norm(a);return len?[Math.abs(len-s.r),G.mul(a,1/len)]:null;
    }
    case 'cone': {
        const local=s.r+z*Math.tan(s.angle),k=Math.cos(s.angle);
        if(local<0)return null;
        return [Math.abs((r-local)*k),G.sub(G.mul(n,k),G.mul(s.a,Math.sin(s.angle)))];
    }
    }
    return null;
}
function legacy(raw){
    const a=O.read(raw),sources={};
    for(const e of a.entries)
        if(e.type===2&&/^(?:Default|Config-[0-9]+-Body)$/.test(e.name))sources[e.name]=Buffer.from(a.stream(e));
    const p=P.legacyBody(sources);
    assert(p);
    const v=X.parse(Buffer.from(p.inner),true);
    assert(!v.error&&v.terminated&&v.consumed===v.total);
    return B.build(v);
}
function graph(raw,q){
    if(q.sel.selected===null)return legacy(raw);
    const a=L.archive(raw);
    const safe=/^(?:Contents\/)?(?:Partition|Config-\d+-(?:Partition|FeatureBodies\/LocalBodies))$/i;
    const A={...a,names:a.names.filter(n=>safe.test(n)),
        read(n){assert(safe.test(n));return a.read(n);}};
    const r=L.sourceRows(A,{ids:[q.sel.selected]},false).get(q.sel.selected);
    const b=L.graphSections(r,'native');
    assert(b&&b.M.faces.length===q.native.faces);
    return b.M;
}
const base=()=>({curves:0,points:0,fullyMeasuredPoints:0,matches:0,maxMetres:0,
    shiftedAccepted:0,partCount:0,curveAllPoints:0});
for(const [k,root]of [['original',ORI],['net',NET]]){
    for(const f of fs.readdirSync(root,{recursive:true}).sort()){
        if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
        const raw=fs.readFileSync(path.join(root,f)), h=hash(raw), q=proof.get(h);
        if(!q||q.group!==k)continue;
        proof.delete(h);
        const m=graph(raw,q);
        const curves=new Set();
        for(const e of m.edges.values()){
            let c=e.curve;
            while(c.type==='trimmed')c=c.basis;
            if(c.type==='intersection')curves.add(c);
        }
        if(!curves.size)continue;
        const measured=new Map(), refused={};
        let count=0,allPoints=0;
        for(const c of curves){
            const type=c.surfaces.map(s=>s.type).sort().join('/');
            const n=measured.get(type)??(measured.set(type,base()),measured.get(type));
            allPoints+=c.chart.length;
            if(c.surfaces.length!==2||c.surfaces.some(s=>!supported.has(s.type))){
                refused[type]=(refused[type]??0)+1;
                continue;
            }
            n.curves++;n.points+=c.chart.length;
            if(!c.chart.length)continue;
            count++;
            let complete=true;
            for(const [j,p]of c.chart.entries()){
                assert(p.length===3&&p.every(Number.isFinite));
                const q0=c.surfaces.map(s=>density(s,p));
                if(q0.some(x=>!x)){complete=false;continue;}
                const value=Math.max(...q0.map(x=>x[0]));
                n.fullyMeasuredPoints++;
                n.maxMetres=Math.max(n.maxMetres,value);
                if(value>T){
                    complete=false;
                    corrections.push({file:h,curveNode:c.node,slot:j,supports:c.surfaces.map(s=>s.type),
                        distancesMetres:q0.map(x=>x[0])});
                    continue;
                }
                n.matches++;
                for(const [i,[,direction]]of q0.entries()){
                    const v=density(c.surfaces[i],G.add(p,G.mul(direction,1e-6)));
                    n.shiftedAccepted+=Number(v!==null&&v[0]<=T);
                }
            }
            if(complete)n.curveAllPoints++;
        }
        for(const [t,n]of measured){
            if(!n.curves)continue;
            const key=k+':'+t,a=shared.get(key)??(shared.set(key,base()),shared.get(key));
            for(const f of Object.keys(a)){
                if(f==='partCount')a[f]++;
                else if(f==='maxMetres')a[f]=Math.max(a[f],n[f]);
                else a[f]+=n[f];
            }
        }
        rows.push({h,group:k,code:q.code,curves:curves.size,allPoints,measuredCurveCount:count,
                   byPair:[...measured].filter(([,n])=>n.curves).sort(),refused});
    }
}
assert.equal(proof.size,0);
rows.sort((a,b)=>a.h.localeCompare(b.h));
process.stdout.write(JSON.stringify({byGroupAndSupport:[...shared].sort(),counterexamples:corrections,rows},null,1)+'\n');
