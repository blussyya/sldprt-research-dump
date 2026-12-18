'use strict';
const fs = require('node:fs'), path = require('node:path'), zlib = require('node:zlib');
const [reader, root, predecessor] = process.argv.slice(2).map(p => path.resolve(p));
const {hash, filtered} = require('../EXP1063/body_fingerprints.cjs');
const {delta} = require('../EXP659/delta_with_forks.cjs');
const P = require(reader + '/src/parasolid/partition');
const X = require(reader + '/src/parasolid/xt');
const {build} = require(reader + '/src/brep/native');
const {edgePath} = require(reader + '/src/brep/volume');
const D = require(reader + '/src/display'), G = require(reader + '/src/geom/eval');
const {boundary, inspect} = require('../EXP1067/finite_trim_boundaries.cjs')(G, edgePath);
const codec = {inflateRaw:zlib.inflateRawSync, inflate:zlib.inflateSync};
const ids = ['3f7e6dc3', '3ec02e9b'];
const pending = new Map(JSON.parse(fs.readFileSync(predecessor))
 .filter(r => ids.includes(r.file.slice(0,8))).map(r => [r.file,r]));
const output = [];

function nativePoints(bytes) {
 const blocks = P.sections(bytes, 0, codec).out;
 const points = [];
 function copy(nodes) {
  for (const n of nodes)
   if (n.type === 29 && Array.isArray(n.values.pvec)) points.push(n.values.pvec);
 }
 for (const [i, s] of blocks.entries()) {
  if (s.kind !== 'partition') continue;
  const data = Buffer.from(s.body), x = X.parse(data, true);
  if (x.error) continue;
  copy(x.nodes);
  const next = blocks[i+1];
  if (next?.kind === 'deltas')
   delta(Buffer.from(next.body), {bytes:data, parsed:x}, X, (_group, nodes) => copy(nodes.values()));
 }
 return points;
}

function literalCounts(streams) {
 return [.44, .56, .0044, .0056].map(n => {
  const widths = [4,8];
  return [n, ...widths.map(w => {
   const b = Buffer.alloc(w);
   if (w === 4) b.writeFloatLE(n); else b.writeDoubleLE(n);
   let hits = 0;
   for (const data of Object.values(streams)) {
    const s = Buffer.from(data);
    for (let i = s.indexOf(b); i >= 0; i = s.indexOf(b, i+1)) hits++;
   }
   return hits;
  })];
 });
}

for (const relative of fs.readdirSync(root,{recursive:true}).sort()) {
 if (!/\.sldprt$/i.test(relative)) continue;
 const bytes = fs.readFileSync(path.join(root,relative)), key = hash(bytes), known = pending.get(key);
 if (!known) continue;
 pending.delete(key);
 const streams = filtered(P.streams(bytes,codec)), source = P.extractPrimary(bytes,streams,codec);
 const model = build(P.assemble(streams,source.name,codec,{}).parsed);
 const points = nativePoints(streams[source.name]);
 const saved = D.parseSLDPRT(bytes, codec.inflateRaw, codec.inflate).faces
  .map(f => ({f, boundary:boundary(f)}));
 const rows = [];
 for (const r of known.rows) {
  const plane = model.faces.find(f => f.id === r.plane);
  const spline = model.faces.find(f => f.id === r.splineNeighbor).surface;
  const edge = model.edges.get(r.edge), e = edgePath(edge,model.vertices);
  const [a,b] = [e.t0,e.t1].map(t => G.curvePoint(e.c,t));
  const v = G.sub(b,a), squared = G.dot(v,v);
  const [u,d] = r.axis === 'u' ? [spline.ku,spline.du] : [spline.kv,spline.dv];
  const [k,j] = r.axis === 'u' ? [spline.kv,spline.dv] : [spline.ku,spline.du];
  const bounds = [u[d],u[u.length-d-1]], fixed = r.axis === 'u' ? 'v' : 'u';
  const euv = [a,b].map(p => G.bsplineProject(spline,p));
  const axis = euv[0][fixed];
  const line = t => G.add(a,G.mul(v,t));
  const uv = (hold,f) => G.surfaceEval(spline,r.axis==='u'?f:hold,r.axis==='u'?hold:f).p;
  const chart = t => uv(axis,bounds[0]+(bounds[1]-bounds[0])*t);
  const admitted = saved.filter(s => {
   if (!s.f.vertices.length ||
       Math.abs(G.surfaceDistance(plane.surface,Array.from(s.f.vertices.slice(0,3))).d)>20e-9) return false;
   const w = inspect(plane,model,s.boundary);
   return w && w.boundaryToTrimMetres<=20e-9 && w.trimEndpointsToBoundaryMetres<=20e-9;
  });
  if (admitted.length !== 1) throw Error('plane match was not unique');
  const positions = admitted[0].boundary.points;
  const match = (p,q) => p.every((x,i) => Object.is(Math.fround(x),q[i]));
  const near = p => positions.map(q => [G.dist(q,p),q]).sort((a,b)=>a[0]-b[0])[0];
  const [difference,mid] = near(chart(.5));
  const vertices = edge.v.map(id => model.vertices.get(id).p);
  const midpointOptions = [
   ['fullChart',chart(.5)],
   ['averageInChart',uv(axis,(euv[0][r.axis]+euv[1][r.axis])/2)],
   ['edgeParameter',G.curvePoint(e.c,(e.t0+e.t1)/2)],
   ['edgeAverage',G.mul(G.add(a,b),.5)],
   ['edgeDifference',line(.5)],
   ['vertexAverage',G.mul(G.add(...vertices),.5)],
   ...[...new Set(k.slice(j,k.length-j))].filter(x=>Math.abs(x-axis)<1e-8)
       .map(x=>['onFixedKnot',uv(x,(bounds[0]+bounds[1])/2)])
  ];
  const r56 = line(.56), cell = (p,t) => G.dot(G.sub(p,a),v)/squared-t;
  rows.push({
   edge:r.edge, plane:r.plane, nativeSpline:r.splineNeighbor,
   specialChartBits:match(chart(.56),near(chart(.56))[1]),
   specialEdgeBits:match(r56,near(r56)[1]),
   shiftedSpecialBits:[.44,.55,.57].map(t=>match(line(t),near(line(t))[1])),
   distanceToNearestNativePointMetres:Math.min(...points.map(p=>G.dist(p,r56))),
   alongEdgeGapToNearestNativePointMetres:Math.min(...points.map(p=>Math.abs(cell(p,.56))*Math.sqrt(squared))),
   midpointDistanceMetres:difference,
   midpointBitDifferenceMagnitudes:chart(.5).flatMap((x,i)=>Object.is(Math.fround(x),mid[i])?[]:[Math.abs(Math.fround(x)-mid[i])]),
   midpointOptions:midpointOptions.map(([name,q])=>[name,match(q,mid)]),
  });
 }
 output.push({file:key,code:known.code,pointStateObservations:points.length,literalCounts:literalCounts(streams),rows});
}
if (pending.size || output.length !== ids.length) throw Error('missing paired files');
console.log(JSON.stringify(output.sort((a,b)=>a.code-b.code),null,1));
