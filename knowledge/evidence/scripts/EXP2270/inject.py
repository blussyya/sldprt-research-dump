from pathlib import Path
import sys

s,d,p=(Path(x) for x in sys.argv[1:])
src=(s/'EXP2266/check.py').read_text()
tr=s/'EXP1844/check.py';trig=tr.read_text()
p0=trig.index('def add(A,B):'); p1=trig.index('def box_dist2(B,C):')
c='def cubic(s):'; a="        assert q['kind']=='CYLINDER'"
assert src.count(a)==src.count(c)==1
src=src.replace(c,trig[p0:p1]+'\n'+p.read_text()+'\n'+c)
src=src.replace(a,a+"""
        mixedRows.append([e['hash'],e['frame'],e['edge'],p['fin'],q['fin'],mixed(e,p,q,P,S1,up,us,bp,bs,pt,pv,qt,qv)])
""")
src=src.replace('out=[]\nfor e','out=[]; mixedRows=[]\nfor e',1)
print(src.replace('from pathlib import Path','from pathlib import Path\nfrom math import factorial',1))
print("assert sorted(x[2] for x in mixedRows)==[112,258,586,608]\nprint(json.dumps(mixedRows,sort_keys=True,separators=(',',':')))")
