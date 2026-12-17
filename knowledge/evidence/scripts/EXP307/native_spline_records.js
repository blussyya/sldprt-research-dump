'use strict';

const fs = require('node:fs');
const path = require('node:path');
const [folder, reader] = process.argv.slice(2);
const xt = require(path.resolve(reader, 'src/parasolid/xt.js'));

const result = [];
for (const name of fs.readdirSync(folder).sort()) {
  if (!name.endsWith('.bin')) continue;
  const [, stream, part] = name.slice(0, -4).split('-');
  const graph = xt.parse(fs.readFileSync(path.join(folder, name)), true);
  if (graph.error) throw Error(graph.error);
  const nodes = new Map(graph.nodes.map(n => [n.index, n]));
  for (const node of graph.nodes) {
    if (node.type !== 136) continue;
    const s = node.values, dim = s.vertex_dim;
    if (dim !== (s.rational ? 4 : 3)) continue;
    const coords = nodes.get(s.bspline_vertices)?.values.vertices;
    const knots = nodes.get(s.knots)?.values.knots?.slice(0, s.n_knots);
    const multiplier = nodes.get(s.knot_mult)?.values.mult?.slice(0, s.n_knots);
    if (!coords || coords.length < s.n_vertices * dim || !knots || !multiplier
        || knots.length !== multiplier.length || multiplier.some(v=>v < 1 || v > 1000)) continue;
    const allKnots = knots.flatMap((v, j) => Array(multiplier[j]).fill(v));
    const direct = new Set(graph.nodes.filter(n=>n.type === 134 && n.values.nurbs === node.index)
                           .map(n=>n.index));
    const aliases = new Set(direct);
    for (const n of graph.nodes) {
      if (n.type === 133 && direct.has(n.values.basis_curve)) aliases.add(n.index);
    }
    const position = (fin) => nodes.get(nodes.get(fin?.values.vertex)?.values.point)?.values.pvec ?? null;
    const edges = graph.nodes.filter(n=>n.type === 16 && aliases.has(n.values.curve)).map(n=>{
      const first = nodes.get(n.values.fin);
      return [n.index, position(first), position(nodes.get(first?.values.other))];
    });
    const trims = graph.nodes.filter(n=>n.type === 133 && direct.has(n.values.basis_curve))
      .map(n=>[n.index, n.values.parm_1, n.values.parm_2, n.values.point_1, n.values.point_2]);
    result.push([Number(stream), Number(part), node.index, s.degree, dim, allKnots,
                 coords.slice(0, s.n_vertices * dim), edges, trims]);
  }
}
process.stdout.write(JSON.stringify(result));
