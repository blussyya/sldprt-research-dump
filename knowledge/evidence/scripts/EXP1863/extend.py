"""Read SP_CURVE sense and keep the 2D child and wrapper senses separate."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
assert s.count('n.type===31))')==1 and s.count("a?.type!==31")==1
s=s.replace('n.type===31))','n.type===137))').replace("n.name==='CIRCLE'","n.name==='SP_CURVE'").replace("bump('circles')","bump('spCurves')").replace('a?.type!==31','a?.type!==137')
k='    const sign=Math.sign(z[1][1]-z[0][1]);assert(sign!==0);\n    orders.push([n.index,a.index,trimOff,off,y,x,z.map(x=>x[0]),sign]);'
assert s.count(k)==1
s=s.replace(k,"""    const sign=(z[1][1]>z[0][1])-(z[1][1]<z[0][1]);
    const childSlot=span(a,'b_curve'), target=nBy.get(a.values.b_curve);
    const rawChild=childSlot&&ptr(childSlot.start);
    assert(childSlot?.kind==='p'&&rawChild?.[0]===a.values.b_curve&&rawChild[1]===childSlot.end-childSlot.start);
    const child=target?.type===134?signed(target):null;
    orders.push([n.index,a.index,trimOff,off,y,x,z.map(x=>x[0]),sign,target?.index??null,child]);""")
print(s,end='')
