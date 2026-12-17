'use strict';

const fs = require('node:fs');
const path = require('node:path');
const [reader] = process.argv.slice(2);
const xt = require(path.resolve(reader, 'src/parasolid/xt.js'));
const graph = xt.parse(fs.readFileSync(0), true);
if (graph.error || !graph.terminated) {
  process.stdout.write(JSON.stringify({error: graph.error || 'body did not terminate'}));
} else {
  const nodes = new Map(graph.nodes.map(n => [n.index,n]));
  const coords = [];
  for(const n of graph.nodes) {
    if (n.type!==18) continue;
    const q=nodes.get(n.values.point);
    if(q?.type===29&&q.values.pvec?.length===3) {
      coords.push([n.index,n.values.node_id??null,q.index,q.values.node_id??null,n.values.attributes_groups??null,q.values.attributes_groups??null,q.values.pvec]);
    }
  }
  process.stdout.write(JSON.stringify({coords}));
}
