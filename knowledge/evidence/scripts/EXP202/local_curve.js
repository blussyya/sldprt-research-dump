'use strict';

const fs = require('node:fs');
const path = require('node:path');
const xt = require(path.resolve(process.argv[2], 'src/parasolid/xt.js'));
const graph = xt.parse(fs.readFileSync(0), true);
if (graph.error) throw new Error(graph.error);
const nodes = new Map(graph.nodes.map(n => [n.index,n]));

const rows = [];
for (const v of graph.nodes.filter(n => n.type === 136)) {
  const x=v.values;
  if (x.rational || x.periodic || x.vertex_dim !== 3) continue;
  const vertices=nodes.get(x.bspline_vertices)?.values.vertices;
  const mult=nodes.get(x.knot_mult)?.values.mult;
  const knots=nodes.get(x.knots)?.values.knots;
  if (!vertices || !mult || !knots) continue;
  if (mult[0] !== x.degree+1 || mult[x.n_knots-1] !== x.degree+1) continue;
  rows.push([v.index,x.degree,x.n_vertices,vertices.slice(0,3*x.n_vertices),
    mult.slice(0,x.n_knots),knots.slice(0,x.n_knots)]);
}
process.stdout.write(JSON.stringify(rows));
