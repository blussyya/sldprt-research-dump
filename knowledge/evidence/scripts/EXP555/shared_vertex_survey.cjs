'use strict';

// EXP-555. Separate intersection edges with one vertex from vertex-free rings.
const fs=require('node:fs');
const path=require('node:path');
const zlib=require('node:zlib');
const crypto=require('node:crypto');
const [fixtures,reader]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(path.join(reader,'src/parasolid/partition'));
const N=require(path.join(reader,'src/brep/native'));
const G=require(path.join(reader,'src/geom/eval'));
const cv={inflateRaw:x=>zlib.inflateRawSync(x),inflate:x=>zlib.inflateSync(x)};
const counts={},rows=[],seen=new Set();
const inc=(k,n=1)=>counts[k]=(counts[k]||0)+n;

for(const file of fs.readdirSync(fixtures,{recursive:true}).filter(x=>/\.sldprt$/i.test(x)&&!x.split(path.sep).includes('not-a-part')).sort()){
  const b=fs.readFileSync(path.join(fixtures,file));
  const sha=crypto.createHash('sha256').update(b).digest('hex');
  if(seen.has(sha))continue;
  seen.add(sha);
  inc('files');
  let native;
  try{
    const streams=Object.fromEntries(Object.entries(P.streams(b,cv)).filter(([name])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(name)));
    const cfg=P.extractPrimary(b,streams,cv);
    if(cfg.candidates.length!==1&&cfg.chosenBy!=='Header2'){
      inc('ambiguousPartition');
      continue;
    }
    native=N.build(P.assemble(streams,cfg.name,cv,{}).parsed);
  }catch{
    inc('notParsed');
    continue;
  }
  inc('parsed');
  for(const e of native.edges.values()){
    const t=e.curve.type==='trimmed'?e.curve.basis:e.curve;
    if(t.type!=='intersection')continue;
    const k=!e.v?'noVertex':e.v[0]===e.v[1]?'sharedVertex':'distinctVertices';
    inc(k);
    if(k==='distinctVertices')continue;
    const a=t.chart[0],z=t.chart.at(-1);
    const length=t.chart.slice(1).reduce((s,q,i)=>s+G.dist(q,t.chart[i]),0);
    const extent=a?Math.max(...t.chart.map(q=>G.dist(q,a))):null;
    const point=e.v?native.vertices.get(e.v[0]).p:null;
    const v={part:sha.slice(0,8),edge:e.id,vertexForm:k,chartPoints:t.chart.length,chartLengthMetres:length,
      chartEndGapMetres:a&&z?G.dist(a,z):null,chartExtentMetres:extent,
      limitTypes:[t.start?.type,t.end?.type],limitGapMetres:t.start&&t.end?G.dist(t.start.p,t.end.p):null};
    if(point)v.limitToVertexMetres=[t.start,t.end].map(q=>q?.p?G.dist(q.p,point):null);
    if(k==='sharedVertex'){
      inc('sharedWithNonzeroChart',Number(extent>1e-9));
      inc('sharedWithLimitsAtVertex',Number(v.limitToVertexMetres.every(x=>x!==null&&x<=1e-9)));
    }else if(v.limitTypes.every(x=>x==='H'))inc('noVertexWithTwoHLimits');
    rows.push(v);
  }
}
rows.sort((a,b)=>a.part.localeCompare(b.part)||a.edge-b.edge);
console.log(JSON.stringify({counts,rows},null,2));
