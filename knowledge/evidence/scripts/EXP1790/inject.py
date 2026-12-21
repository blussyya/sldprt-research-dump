"""Add raw p-curve and support arrays to the existing active FIN source replay."""
from pathlib import Path
import sys
src, add = map(Path, sys.argv[1:])
s=src.read_text()
a='function curveWitness('
b='return {aux:si,owner:ptr(t,'
assert s.count(a)==s.count(b)==1
sys.stdout.write(s.replace(a,add.read_text()+'\n'+a).replace(
    b,'return {geometrySource:inputsToEvaluate(t,basis,pf,pr),aux:si,owner:ptr(t,'))

