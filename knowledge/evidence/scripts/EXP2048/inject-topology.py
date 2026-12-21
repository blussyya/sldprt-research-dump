from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
def edit(x,y):
    global s
    assert s.count(x)==1
    s=s.replace(x,y)
edit("picks=proof.rows.filter(r=>r[8]==='localOnlyBaseline'&&r[5]===r[6]&&r.at(-1)==='member1');","picks=proof.rows;")
edit("assert(picks.length===183);","assert(picks.length===3);")
edit("assert(ls.every(x=>faceSet.has(x[12])));","assert(ls.every(x=>ownedFaces.length===x[12]));")
edit("const top={rosters,faceRosters","const supportTypes=ownedFaces.map(f=>N.get(f.values.surface)?.name??null); const curveTypes=edges.map(e=>N.get(e.values.curve)?.name??null);\n   const top={supportTypes,curveTypes,rosters,faceRosters")
edit('at:s.start,g,bodies:L.bodies(g)};', 'at:s.start,g,bytes,bodies:L.bodies(g)};')
edit('   groups.push({top,stream:', '''   const fields={};
   for(const a of f.g.nodes)if(a.type===81&&a.values.owner===b.ptr){
     const def=N.get(a.values.definition),id=N.get(def?.values.identifier),name=id?.values.string;
     if(!['ATOM_ID_2001','BODY_IN_LIGHTWEIGHT_PERM','LAST_BODY_MODIFYING_FEATURE_ID'].includes(name))continue;
     const cells=a.values.fields.map(i=>N.get(i)).filter(i=>i?.type===82);
     assert(cells.length===1&&cells[0].length===1&&!Object.hasOwn(fields,name));
     const span=f.g.spans.find(x=>x.node===cells[0].index&&x.label==='INT_VALUES.values');
     assert(span?.kind==='d'&&span.end-span.start===4);
     const value=f.g.header.littleEndian?f.bytes.readInt32LE(span.start):f.bytes.readInt32BE(span.start);
     assert.deepEqual(cells[0].values.values,[value]);fields[name]=[a.index,cells[0].index,span.start,span.end,value];
   }
   assert(fields.BODY_IN_LIGHTWEIGHT_PERM?.at(-1)===1&&fields.ATOM_ID_2001?.at(-1)===b.atom&&fields.LAST_BODY_MODIFYING_FEATURE_ID?.at(-1)===b.modifier);
   groups.push({top,fields,stream:''')
print(s,end='')
