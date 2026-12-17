'use strict';

// EXP-557. Compare saved blend sections before and after the interpolant.
const fs=require('node:fs');
const path=require('node:path');
const zlib=require('node:zlib');
const crypto=require('node:crypto');
const [fixture,reader]=process.argv.slice(2).map(x=>path.resolve(x));
const load=n=>require(path.join(reader,'src',n));
const P=load('parasolid/partition');
const N=load('brep/native');
const G=load('geom/eval');
const F=load('brep/fit');
const cv={inflateRaw:x=>zlib.inflateRawSync(x),inflate:x=>zlib.inflateSync(x)};
const raw=fs.readFileSync(fixture);
const id=crypto.createHash('sha256').update(raw).digest('hex');
const expected=['a0438bdbd4eccc4231120e7295877d8dd9d230e7315f3b2c5f442e58128058c5','16b47c73f218edf4db9032436d6973f4a08d97e0f512d1a2e128bb9377b37c79'];
if(!expected.includes(id))throw Error('wrong fixture');
const streams=Object.fromEntries(Object.entries(P.streams(raw,cv)).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
const cfg=P.extractPrimary(raw,streams,cv);
const n=N.build(P.assemble(streams,cfg.name,cv,{}).parsed);
const fits=[];
for(const f of n.faces){
  const b=f.surface;
  if(b.type!=='blend')continue;
  const c=b.spine?.type==='trimmed'?b.spine.basis:b.spine;
  if(c.type!=='intersection')continue;
  const fit=F.blendSurface(b,f,n,{tolerance:1e-8});
  fits.push([f,b,c,fit]);
}

const rows=[];
for(const [f,b,c,fit] of fits){
  const radius=Math.abs(b.range[0]);
  const pts=c.chart;
  const spine=F.spineOf(b,1e-8);
  const backs=[];
  for(const [i,support] of b.surfaces.entries()){
    const first=new Map(),last=new Map();
    const forward=pts.map(p=>F.contact(b,i,p,first));
    const reverse=pts.slice().reverse().map(p=>F.contact(b,i,p,last)).reverse();
    const reset=pts.map(p=>F.contact(b,i,p,new Map()));
    const gap=(series)=>pts.map((p,j)=>Math.abs(G.dist(series[j],p)-radius));
    const r=gap(reset);
    backs.push({type:support.type,
      forwardRadiusErrorMetres:Math.max(...gap(forward)),
      reverseRadiusErrorMetres:Math.max(...gap(reverse)),
      resetRadiusErrorMetres:Math.max(...r),
      countWithinMicrometre:r.filter(x=>x<=1e-6).length,
      maxContactDirectionGapMetres:Math.max(...forward.map((p,j)=>G.dist(p,reverse[j])))});
  }
  rows.push({face:f.id,chartPoints:pts.length,sectionRadiusMetres:radius,
    supportUsesBlend:b.surfaces.some(s=>s.type==='blend'),observation:backs,
    spineFitErrorMetres:spine.error,surfaceFitErrorMetres:fit.error,
    fittedSpineColumns:fit.surface.ctrl.length});
}
console.log(JSON.stringify({part:id.slice(0,8),rows},null,2));
