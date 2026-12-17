'use strict';

// EXP-555. Check the two FIN pointers and the saved chart of edge 1444.
const fs=require('node:fs');
const path=require('node:path');
const zlib=require('node:zlib');
const crypto=require('node:crypto');
const Module=require('node:module');
const [fixture,reader,scratch]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(path.join(reader,'src/parasolid/partition'));
const N=require(path.join(reader,'src/brep/native'));
const G=require(path.join(reader,'src/geom/eval'));
const file=path.join(reader,'src/brep/fit.js');
const original=fs.readFileSync(file,'utf8');
const anchor='const t=chordParams(pts);if(!dense)offBranch=0;';
if(original.split(anchor).length!==2)throw Error('fit source moved');
const probe=new Module(file,module);
probe.filename=file;
probe.paths=Module._nodeModulePaths(path.dirname(file));
const samples=[];
globalThis.measureSharedEdgeFit=(pts,t)=>samples.push({
  samples:pts.length,
  identicalNeighbourCount:pts.filter((p,j)=>j&&G.dist(p,pts[j-1])===0).length,
  uniqueChordParameters:new Set(t).size,
});
probe._compile(original.replace(anchor,anchor+'globalThis.measureSharedEdgeFit(pts,t);'),file);
const F=probe.exports;
const cv={inflateRaw:x=>zlib.inflateRawSync(x),inflate:x=>zlib.inflateSync(x)};

const bytes=fs.readFileSync(fixture);
const id=crypto.createHash('sha256').update(bytes).digest('hex');
if(id!=='4e9cf194f8e7d5f86426ad27ba0ff79236acdb75fa8f910c4351abd578e157d0')throw Error('wrong fixture');
const streams=Object.fromEntries(Object.entries(P.streams(bytes,cv)).filter(([name])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(name)));
const cfg=P.extractPrimary(bytes,streams,cv);
const xt=P.assemble(streams,cfg.name,cv,{}).parsed;
if(xt.error)throw Error(xt.error);
const native=N.build(xt);
const nodes=new Map(xt.nodes.map(n=>[n.index,n]));
const edge=xt.nodes.find(n=>n.name==='EDGE'&&n.values.node_id===1444);
const first=nodes.get(edge.values.fin),second=nodes.get(first.values.other);
if(first.name!=='FIN'||second.name!=='FIN'||second.values.other!==first.index)throw Error('FIN chain');
const target=native.edges.get(1444),c=target.curve.type==='trimmed'?target.curve.basis:target.curve;
const vertex=native.vertices.get(target.v[0]).p;
const length=c.chart.slice(1).reduce((s,q,i)=>s+G.dist(q,c.chart[i]),0);
let fitError;
try{F.edgeCurve(target,c,vertex,vertex,{tolerance:1e-8});}catch(e){fitError=e.message;}
const out={part:id.slice(0,8),edge:target.id,vertex:target.v[0],sameVertex:target.v[0]===target.v[1],
  rawEdgeBytes:[edge.start,edge.end],rawFinBytes:[[first.start,first.end],[second.start,second.end]],
  rawFinVertex:[first.values.vertex,second.values.vertex],finSenses:[first.values.sense,second.values.sense],
  supportTypes:c.surfaces.map(s=>s.type),chartPoints:c.chart.length,chartLengthMetres:length,
  chartEndGapMetres:G.dist(c.chart[0],c.chart.at(-1)),limitTypes:[c.start.type,c.end.type],
  limitVertexGapMetres:[c.start,c.end].map(q=>G.dist(q.p,vertex)),
  maximumNativeSurfaceGapMetres:Math.max(...c.chart.flatMap(q=>c.surfaces.map(s=>Math.abs(G.surfaceDistance(s,q).d)))),
  fitError,fitSamples:samples};
if(scratch)fs.writeFileSync(scratch,JSON.stringify({points:c.chart}));
console.log(JSON.stringify(out,null,2));
