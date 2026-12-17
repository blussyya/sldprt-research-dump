'use strict';

const fs = require('node:fs');
const path = require('node:path');
const [root, reader] = process.argv.slice(2);
const xt = require(path.resolve(reader, 'src/parasolid/xt.js'));

const result = [];
for (const file of fs.readdirSync(root).sort()) {
  if (!file.endsWith('.bin')) continue;
  const identity = file.slice(0, -4).split('-');
  const raw = fs.readFileSync(path.join(root, file));
  const graph = xt.parse(raw, true);
  if (graph.error) throw new Error(file + ': ' + graph.error);
  const nodes = new Map(graph.nodes.map(n => [n.index, n]));
  for (const node of graph.nodes) {
    if (node.type !== 136) continue;
    const v = node.values;
    if (!v.rational || v.vertex_dim !== 4) continue;
    const data = nodes.get(v.bspline_vertices)?.values.vertices;
    if (!data || data.length < v.n_vertices * 4) continue;
    result.push([...identity, node.index, v.degree, v.periodic,
      data.slice(0, v.n_vertices * 4)]);
  }
}
process.stdout.write(JSON.stringify(result));
