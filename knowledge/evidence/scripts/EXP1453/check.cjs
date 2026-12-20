'use strict';

const assert=require('node:assert/strict'), fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto');
const [R,S,NET,PROOF]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const G=require(R+'/src/geom/eval');
const hash=b=>createHash('sha256').update(b).digest('hex');
const proof=new Map(JSON.parse(fs.readFileSync(PROOF)).rows.filter(r=>r.native?.faces).map(r=>[r.h,r]));
function graph(raw,q){
    assert.equal(q.sel.selected,0);
    const a=L.archive(raw);
    const safe=/^(?:Contents\/)?(?:Partition|Config-\d+-(?:Partition|FeatureBodies\/LocalBodies))$/i;
    const A={...a,names:a.names.filter(n=>safe.test(n)),
        read(n){assert(safe.test(n));return a.read(n);}};
    const r=L.sourceRows(A,{ids:[q.sel.selected]},false).get(q.sel.selected);
    const b=L.graphSections(r,'native');
    assert(b&&b.M.faces.length===q.native.faces);
    return b.M;
}

const wanted=new Set(['c9955b7c0475ef47d855a2c8d029914f88642889fbb8b60142af13e004c8d0f4','ce779048d9729d26ab0d1ac66aeb529f420dd1e07a048924d6e65053c4b5e29b']); const found=new Set();
for(const f of fs.readdirSync(NET).sort()){
if(!/\.sldprt$/i.test(f))continue;const raw=fs.readFileSync(path.join(NET,f)),h=hash(raw);
if(!wanted.has(h)||found.has(h))continue;found.add(h);
const q=proof.get(h);const m=graph(raw,q);
for(const e of m.edges.values()){
let c=e.curve;while(c.type==='trimmed')c=c.basis;
if(c.type!=='intersection'||c.surfaces.map(s=>s.type).sort().join('/')!=='cylinder/swept')continue;
const [s,t]=c.surfaces[0].type==='swept'?c.surfaces:[c.surfaces[1],c.surfaces[0]];

const {add,sub,mul,dot,norm,dist,surfaceEval,surfaceInverse}=G;
const perp=v=>sub(v,mul(t.a,dot(v,t.a)));
const normal=G.cross(t.a,s.d);
const foot=(u,sg)=>{
 const p=surfaceEval(s,u,0).p,q=perp(sub(p,t.p)),b=dot(q,s.d),w=Math.abs(dot(q,normal));
 // Factoring r² − w² avoids subtracting two nearly equal radial squares.
 const disc=(t.r-w)*(t.r+w);
 if(disc<0)return null;
 return [add(p,mul(s.d,-b+sg*Math.sqrt(disc))),disc];
};
assert.equal(c.start.type,'L');assert.equal(c.end.type,'L');assert(Math.abs(dot(s.d,t.a))<1e-15);const limits=[c.start.p,c.end.p], uv=limits.map(p=>surfaceInverse(s,p)), us=uv.map(x=>x.u);
const endSigns=limits.map(p=>dot(perp(sub(p,t.p)),s.d));
const sg=Math.sign(endSigns[0]);
const limitErr=Math.max(...limits.map((p,i)=>dist(p,foot(us[i],sg)?.[0]??[Infinity,0,0])));
const start=m.vertices.get(e.v[0]).p,end=m.vertices.get(e.v[1]).p;
const vertexErr=Math.min(Math.max(dist(start,limits[0]),dist(end,limits[1])),Math.max(dist(start,limits[1]),dist(end,limits[0])));
let sample=0, minDisc=Infinity;
for(let i=0;i<=64;i++){const u=us[0]+i*(us[1]-us[0])/64,e=foot(u,sg);if(e){sample++;minDisc=Math.min(minDisc,e[1]);}}
let held=0,opp=Infinity, count=0,inside=0;
for(const p of c.chart.slice(1,-1)){count++;const {u}=surfaceInverse(s,p);if(u>=Math.min(...us)-1e-12&&u<=Math.max(...us)+1e-12)inside++;
held=Math.max(held,dist(p,foot(u,sg)?.[0]??[Infinity,0,0]));
opp=Math.min(opp,dist(p,foot(u,-sg)?.[0]??[Infinity,0,0]));}
const limitChecks=limits.map((p,i)=>({sweptMetres:dist(p,surfaceEval(s,uv[i].u,uv[i].v).p),
 cylinderMetres:Math.abs(norm(perp(sub(p,t.p)))-t.r),discriminantSquareMetres:foot(us[i],sg)?.[1],
 rootMetres:dist(p,foot(us[i],sg)?.[0]??[Infinity,0,0]),
 otherRootMetres:dist(p,foot(us[i],-sg)?.[0]??[Infinity,0,0])}));
const domain=G.curveRange(s.curve);
const snapMetres=Math.max(...us.map(u=>dist(surfaceEval(s,u,0).p,surfaceEval(s,Math.min(domain[1],Math.max(domain[0],u)),0).p)));
const hullMarginMetres=t.r-Math.max(...s.curve.ctrl.map(p=>Math.abs(dot(sub(p,t.p),normal))));
const positiveWeights=!s.curve.weights||s.curve.weights.every(w=>w>0);
const edgeToleranceMetres=e.tolerance; const sameSense=e.sameSense; const directOrder=Math.max(dist(start,limits[0]),dist(end,limits[1]))<=Math.max(dist(start,limits[1]),dist(end,limits[0])); console.log(JSON.stringify({h,code:q.code,config:q.sel.selected,edge:e.id,curve:c.node,swept:s.node,cylinder:t.node,us,sg,endSigns,limitChecks,snapMetres,hullMarginMetres,positiveWeights,limitErr,vertexErr,sample,minDisc,held,opp:count?opp:null,count,inside,edgeToleranceMetres,sameSense,directOrder}));
}
}
assert.equal(found.size,wanted.size);
