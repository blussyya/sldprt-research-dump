'use strict';

// EXP-559. Check where the tangent-cylinder branch repeats on other parts.
const fs=require('node:fs');
const path=require('node:path');
const zlib=require('node:zlib');
const crypto=require('node:crypto');
const [fixtures,reader]=process.argv.slice(2).map(x=>path.resolve(x));
const load=n=>require(path.join(reader,'src',n));
const P=load('parasolid/partition');
const N=load('brep/native');
const G=load('geom/eval');
const cv={inflateRaw:x=>zlib.inflateRawSync(x),inflate:x=>zlib.inflateSync(x)};
const counts={},items=[],seen=new Set();
const inc=(k,n=1)=>counts[k]=(counts[k]||0)+n;
const {add,sub,mul,dot,norm,dist}=G;

for(const file of fs.readdirSync(fixtures,{recursive:true}).filter(x=>/\.sldprt$/i.test(x)&&!x.split(path.sep).includes('not-a-part')).sort()){
  const raw=fs.readFileSync(path.join(fixtures,file));
  const sha=crypto.createHash('sha256').update(raw).digest('hex');
  if(seen.has(sha))continue;
  seen.add(sha);
  inc('parts');
  let n;
  try{
    const streams=Object.fromEntries(Object.entries(P.streams(raw,cv)).filter(([name])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(name)));
    const cfg=P.extractPrimary(raw,streams,cv);
    if(cfg.candidates.length!==1&&cfg.chosenBy!=='Header2'){
      inc('ambiguousPartition');
      continue;
    }
    n=N.build(P.assemble(streams,cfg.name,cv,{}).parsed);
  }catch{
    inc('notParsed');
    continue;
  }
  inc('parsed');
  for(const e of n.edges.values()){
    const t=e.curve.type==='trimmed'?e.curve.basis:e.curve;
    if(t.type!=='intersection'||t.surfaces.some(s=>s.type!=='cylinder'))continue;
    inc('twoCylinderIntersections');
    const [A,B]=t.surfaces.slice().sort((a,b)=>b.r-a.r),a=A.a,b=B.a;
    if(Math.abs(dot(a,b))>1e-12)continue;
    inc('perpendicular');
    const pa=add(A.p,mul(a,dot(sub(B.p,A.p),a)));
    const pb=add(B.p,mul(b,dot(sub(A.p,B.p),b)));
    const direction=sub(pb,pa);
    const d=norm(direction);
    if(!d)continue;
    const eps=A.r-B.r-d;
    if(Math.abs(eps)>1e-6)continue;
    inc('withinMicrometreOfTangency');
    const exact=Math.abs(eps)<=64*Number.EPSILON*A.r;
    inc(exact?'withinRoundoff':'nearButOutsideRoundoff');
    const w=mul(direction,1/d), sign=t.chart.map(p=>Math.sign(dot(sub(p,pa),b))).filter(Boolean);
    if(!sign.length)continue;
    const oneBranch=sign.every(x=>x===sign[0]);
    const angle=p=>Math.atan2(dot(sub(p,pb),a),dot(sub(p,pb),w));
    const gaps=t.chart.map(p=>{
      const theta=angle(p),D=B.r*Math.cos(theta),Y=B.r*Math.sin(theta);
      const x=Math.sqrt(Math.max(0,2*B.r*Math.sin(theta/2)**2*(A.r+d+D)));
      const q=add(pb,add(mul(w,D),mul(a,Y)));
      return [dist(p,add(q,mul(b,x*sign[0]))),dist(p,add(q,mul(b,-x*sign[0])))];
    });
    const match=Math.max(...gaps.map(x=>x[0]));
    inc(exact?'roundoffGuardedCharts':'uncheckedNearCharts');
    inc(exact?'guardedMatchesAt1nm':'nearMatchesAt1nm',Number(match<=1e-9));
    inc(exact?'guardedOppositeMatchesAt1nm':'nearOppositeMatchesAt1nm',Number(Math.max(...gaps.map(x=>x[1]))<=1e-9));
    inc(exact?'guardedOneBranch':'nearOneBranch',Number(oneBranch));
    const theta=t.chart.map(angle);
    const turn=theta.slice(1).reduce((s,q,i)=>s+Math.atan2(Math.sin(q-theta[i]),Math.cos(q-theta[i])),0);
    items.push({part:sha.slice(0,8),edge:e.id,vertexForm:!e.v?'none':e.v[0]===e.v[1]?'shared':'distinct',
      chartPoints:t.chart.length,angleSumRadians:turn,withinRoundoff:exact,oneBranch,
      maxSelectedGapMetres:match,maxOppositeGapMetres:Math.max(...gaps.map(x=>x[1])),tangencyGapMetres:eps});
  }
}
items.sort((a,b)=>a.part.localeCompare(b.part)||a.edge-b.edge);
console.log(JSON.stringify({counts,items},null,2));
