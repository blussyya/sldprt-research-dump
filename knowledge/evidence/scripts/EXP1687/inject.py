"""Reuse the verified LocalBodies reader and fixed-name attribute checker."""
from pathlib import Path
import sys

syntax,attrs,module,output=map(Path,sys.argv[1:])
attr=attrs.read_text()
start=attr.index('const allow=')
stop=attr.index('async function main()')
body=attr[start:stop]
module.write_text("'use strict';\nconst assert=require('node:assert/strict');\n"+body+"module.exports={measure,counts,controls,shapes};\n")
js=syntax.read_text()
js=js.replace('const [R,S,ROOT,SC,JOIN,OVER,TP,TO]=process.argv.slice(2,10).map(x=>path.resolve(x));',
'''const [R,S,ROOT,SC,JOIN,OVER,TP,TO,SP,SO,ATTR]=process.argv.slice(2,13).map(x=>path.resolve(x));
const attr=require(ATTR);''')
js=js.replace("const ranges=process.argv[10]==='--ranges';","const ranges=process.argv[13]==='--ranges';")
js=js.replace("for(const q of JSON.parse(fs.readFileSync(SC)))",'''const [syntaxProof,syntax]=load(SP,SO);
const overlap={static:{},geometry:{},topology:{},syntax:{}},roles={};
for(const q of JSON.parse(fs.readFileSync(SC)))''')
start=js.index('function inspect(')
end=js.index('let oleLib;',start)
js=js[:start]+r'''
function inspect(bytes,g,r){
 const k=key(r.h,r.stream,r.frame);
 const a0=geometry.get(k),a1=topology.get(k),a2=syntax.get(k);
 assert(a0&&a1&&a2);
 geometry.delete(k);topology.delete(k);syntax.delete(k);
 const overlays=[...a0.map(s=>[...s,'geometry']),...a1.map(s=>[...s,'topology']),...a2.map(s=>[...s,'syntax'])]
                .sort((a,b)=>a[0]-b[0]);
 assert(overlays.every(([a,z],j)=>a<z&&(!j||overlays[j-1][1]<=a)));
 let p=0;
 for(const [a,z] of overlays){
  while(r.labels[p][1]<=a)p++;
  assert(r.labels[p][0]<=a&&z<=r.labels[p][1]&&r.labels[p][2]==='plain');
 }
 const checked=attr.measure(g,bytes),edits=[],excluded={};
 let i=0,j=0,outBytes=0,priorTotal=0;
 for(const [a,z,label] of checked.spans){
  assert(0<=a&&a<z&&z<=r.bytes);
  while(r.labels[i][1]<=a)i++;
  const base=r.labels[i];
  assert(base[0]<=a&&z<=base[1]);
  while(j<overlays.length&&overlays[j][1]<=a)j++;
  if(base[2]!=='plain'){
    bump(overlap.static,base[2],z-a);bump(excluded,'static',z-a);priorTotal+=z-a;continue;
  }
  if(overlays[j]?.[0]<z){
    const [x,y,before,index]=overlays[j];
    assert.equal(x,a);assert.equal(y,z);
    if(index==='syntax'){
      assert.equal(before,'xtSyntax.node.variableArrayLength');
      assert(/CountBE32$|Length$/.test(label));
    }
    bump(overlap[index],before,z-a);bump(excluded,index,z-a);priorTotal+=z-a;continue;
  }
  edits.push([a,z,label]);bump(roles,label,z-a);outBytes+=z-a;
 }
 const row=JSON.stringify([r.h,r.stream,r.frame,edits]),assignmentDigest=sha(Buffer.from(row));
 if(ranges)console.log(row);
 assert.equal(checked.spans.reduce((s,x)=>s+x[1]-x[0],0),outBytes+priorTotal);
 return {take:outBytes,spans:edits.length,checkedSpans:checked.spans.length,excluded,
         overlayBytes:overlays.reduce((s,x)=>s+x[1]-x[0],0),assignmentDigest,
         byLabel:checked.byLabel,scalarCases:checked.scalarCases};
}
'''+js[end:]
js=js.replace("const referenceTopo=topologyProof.get(k)","const referenceTopo=topologyProof.get(k)")
js=js.replace("    priorProof.delete(k);topologyProof.delete(k);",'''    const referenceSyntax=syntaxProof.get(k);
    assert(referenceSyntax&&referenceSyntax.expandedDigest===proof.expandedDigest&&referenceSyntax.streamDigest===proof.streamDigest);
    assert.deepEqual(referenceSyntax.offsets,proof.offsets);
    priorProof.delete(k);topologyProof.delete(k);syntaxProof.delete(k);''')
js=js.replace("bump(counts,'newSyntaxBytes',q.take);","bump(counts,'newAttributeBytes',q.take);")
js=js.replace("coarseAfterThreeIndexes:prior-q.overlayBytes-q.take","coarseAfterFourIndexes:prior-q.overlayBytes-q.take")
js=js.replace("&&!topology.size&&frames.length===289","&&!topology.size&&!syntax.size&&!syntaxProof.size&&frames.length===289")
js=js.replace("{counts,families,controls,\n    orderedAssignmentDigest","{counts,roles,overlap,attributeCounts:attr.counts,attributeControls:attr.controls,attributeShapes:attr.shapes,\n    orderedAssignmentDigest")
output.write_text(js)
