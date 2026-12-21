"""Read nine named literal sense fields, not their geometric effect."""
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
a=s.index('  for(const n of g.nodes.filter(n=>n.type===31)){')
b=s.index('  rows.sort',a)
body="""  const names=new Map([[32,'ELLIPSE'],[52,'CONE'],[53,'SPHERE'],[54,'TORUS'],[56,'BLENDED_EDGE'],[59,'BLEND_BOUND'],
                       [67,'SWEPT_SURF'],[68,'SPUN_SURF'],[124,'B_SURFACE']]);
  for(const n of g.nodes.filter(n=>names.has(n.type))){
    assert(n.name===names.get(n.type));
    const q=span(n,'sense');
    if(!q){
      assert(!Object.hasOwn(n.values,'sense'));
      bump(n.name+'.omitted');
      continue;
    }
    const [a,x]=signed(n);
    rows.push([n.index,n.name,a,x,I.get(n.index).end-I.get(n.index).start]);
    bump('senseWords');
    bump(n.name+'.literal'+(x===43?'Plus':'Minus'));
    for(const d of [-4,-2,2,4]){
      bump('controlTrials');
      if(b[a+d]!==x)continue;
      bump('shiftedSign');
      if(valid(n,d))bump('shiftedCompound');
    }
  }
"""
print((s[:a]+body+s[b:]).replace('rows.sort((a,b)=>a[1]-b[1])','rows.sort((a,b)=>a[2]-b[2])'),end='')
