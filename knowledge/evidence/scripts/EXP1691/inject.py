"""Reuse the verified LocalBodies container and four optional indexes."""
from pathlib import Path
import sys

s=Path(sys.argv[1]).read_text()
s=s.replace('TP,TO,SP,SO,ATTR]=process.argv.slice(2,13)','TP,TO,SP,SO,AP,AO]=process.argv.slice(2,14)')
s=s.replace('const attr=require(ATTR);','')
s=s.replace("const ranges=process.argv[13]", "const ranges=process.argv[14]")
p=s.index('const overlap=')
z=s.index('for(const q of JSON.parse(fs.readFileSync(SC)))',p)
s=s[:p]+'''const [attributeProof,attrs]=load(AP,AO);
const overlap={static:{},0:{},1:{},2:{},3:{}},roles={},controlsCarrier={},outcomes={};
'''+s[z:]
a=s.index('function inspect(')
b=s.index('let oleLib;',a)
replacement=Path(sys.argv[2]).read_text().replace('bump(controls,','bump(controlsCarrier,')
s=s[:a]+replacement+s[b:]
s=s.replace("    priorProof.delete(k);topologyProof.delete(k);syntaxProof.delete(k);",
'''    const referenceAttr=attributeProof.get(k);
    assert(referenceAttr&&referenceAttr.expandedDigest===proof.expandedDigest&&referenceAttr.streamDigest===proof.streamDigest);
    assert.deepEqual(referenceAttr.offsets,proof.offsets);
    priorProof.delete(k);topologyProof.delete(k);syntaxProof.delete(k);attributeProof.delete(k);''')
s=s.replace("bump(counts,'newAttributeBytes',q.take);","bump(counts,'newCarrierBytes',q.take);")
s=s.replace("coarseAfterFourIndexes:","coarseAfterFiveIndexes:")
s=s.replace("&&!syntaxProof.size&&frames.length===289","&&!syntaxProof.size&&!attrs.size&&!attributeProof.size&&frames.length===289")
s=s.replace("roles,overlap,attributeCounts:attr.counts,attributeControls:attr.controls,attributeShapes:attr.shapes,",
            "roles,overlap,outcomes,controls:controlsCarrier,")
sys.stdout.write(s)
