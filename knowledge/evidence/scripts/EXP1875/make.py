from pathlib import Path
import sys
s=Path(sys.argv[1]); t=Path(sys.argv[2]); d=Path(__file__).parent
raw=(s/'EXP1516/census.cjs').read_text()
convex=(s/'EXP1573/check.cjs').read_text()
whole=(t/'read.cjs').read_text()
fragment=whole[whole.index('   function root(face)'):whole.index('   groups.push({top,')]
a=fragment.index('   const trims=')
b=fragment.index('   const B=N.get(b.ptr);',a)
fragment=fragment[:a]+fragment[b:]
print((d/'head.cjs').read_text())
print(raw.split('const out=[];\nfor(const [group,root]')[0])
print(convex.split('const total=[];')[0])
print('function topology(g,b,N){const f={g};')
print(fragment)
print('return top;}')
ann=(s/'EXP1522/census.cjs').read_text().split('const out=[];\nfor(const [group,root]')[0]
axis=(s/'EXP1581/read.cjs').read_text()
print('const bandCheck=(()=>{')
print(ann)
print('return check;})();')
print('const meridianCheck=(()=>{')
print(axis[axis.index('function maps('):axis.index('const out=[];\nfor(const [group,root]')])
print('return certify;})();')
print((d/'raw.inc').read_text())
print((d/'tail.cjs').read_text())
