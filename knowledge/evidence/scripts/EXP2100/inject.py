from pathlib import Path
from subprocess import check_output
import sys
raw=Path(sys.argv[1]).resolve()
S=raw.parents[1]
def inspect(exp):
    src=check_output([sys.executable,'-B',str(S/exp/'inject.py'),str(raw)],text=True)
    assert src.count('function inspect(')==1
    return src.replace('function inspect(',f'function from{exp}(',1)
base=inspect('EXP2090')
tag='isChartSupport:B.some(q=>q===S0),pointPlane:h?off(h):null,'
assert base.count(tag)==1
base=base.replace(tag,tag+'privateXYZ:h,')
print(inspect('EXP2084'))
print(base)
print("""function inspect(b,x,t,proof){
 const topology=fromEXP2090(b,x,t,proof);
 if(!topology)return null;
 const spanSet=fromEXP2084(b,x,t,proof);
 const ids=new Set(topology.rows.map(r=>r.intersection));
 const spline=spanSet.rows.filter(r=>ids.has(r.curve));
 assert(spline.length===7);
 return {topology:topology.rows,spline};
}""")
