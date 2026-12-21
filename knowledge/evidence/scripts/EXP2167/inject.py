"""Add the analytic support words to the active FIN source replay."""
from pathlib import Path
import sys
src, extra=map(Path,sys.argv[1:])
t=src.read_text()
a='function curveWitness('
b='return {aux:si,owner:ptr(t,'
assert t.count(a)==t.count(b)==1
t=t.replace(a,extra.read_text()+'\n'+a)
t=t.replace(b,'return {analyticPayload:analyticInput(t,basis,pf,pr,l,r,b,es),aux:si,owner:ptr(t,')
sys.stdout.write(t)

