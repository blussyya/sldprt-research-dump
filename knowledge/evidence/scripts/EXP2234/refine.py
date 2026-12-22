from pathlib import Path
import sys
p,q=map(Path,sys.argv[1:])
s=p.read_text()
x='unproved=0; pieces=0; actualViolations=[]; withheldWithoutWitness=0'
assert s.count(x)==1
s=s.replace(x,x+'; recorded=[]')
x='        if not all(magnitude(x,y,D0-shift) for x in A for y in B):'
y="""        pL,pH=p0+l*(p1-p0),p0+r*(p1-p0)
        qL,qH=q0+l*(q1-q0),q0+r*(q1-q0)
        status=all(magnitude(x,y,D0-shift) for x in A for y in B)
        recorded.append((pL,qL,pH,qH,status))
        if not status:"""
assert s.count(x)==1
print(s.replace(x,y)+'\n'+q.read_text(),end='')
