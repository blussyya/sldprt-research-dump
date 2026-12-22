from pathlib import Path
import sys

P,D=map(Path,sys.argv[1:])
s=P.read_text()
start=s.index('function compoundNames(')
end=s.index('\nfunction library(',start)
t=(D/'scan.cjs').read_text()
assert t.count('/* physical OLE parent reader */')==1
D0=(P.parent.parent/'EXP1670/check.cjs').read_text()
a=D0.index('function decode(');b=D0.index('function guardedSplines(',a)
assert t.count('/* checked native frame decoder */')==1
print(t.replace('/* physical OLE parent reader */',s[start:end]).replace('/* checked native frame decoder */',D0[a:b]),end='')
