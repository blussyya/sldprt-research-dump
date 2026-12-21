"""Report literal face/plane senses and exact displaced controls alongside the plane comparison."""
from pathlib import Path
import subprocess
import sys

P=Path(sys.argv[1])
s=subprocess.check_output(['python',str(P/'EXP1921/inject.py'),str(P/'EXP1594/native_planes.cjs')],text=True)
a='planes.push([f.values.node_id,w,plane.values.pvec,q.map(x=>x/len),q])'
assert s.count(a)==1
s=s.replace(a,'planes.push([f.values.node_id,w,plane.values.pvec,q.map(x=>x/len),q,f.values.sense,plane.values.sense])')
a='    orientationDot:dot(actual[1],t[3])'
assert s.count(a)==1
s=s.replace(a,'    faceSense:t[5],planeSense:t[6],orientationDot:dot(actual[1],t[3])')
a='   let matchingName=0,shifted=0,others=0;'
assert s.count(a)==1
s=s.replace(a,'   let matchingName=0,shifted=0,others=0,shiftExact=0,otherBit=0;')
a='     matchingName++;'
assert s.count(a)==1
s=s.replace(a,a+'''
     shiftExact+=shift.filter(([p,n])=>p.every((w,j)=>Object.is(w,t[2][j]))&&
                [1,-1].some(s=>n.every((w,j)=>Object.is(w,s*t[4][j])))).length;
''')
a='    }else others+=Number(positive);'
assert s.count(a)==1
s=s.replace(a,'''    }else{
      others+=Number(positive);
      if(actual[0].every((w,j)=>Object.is(w,t[2][j]))&&[1,-1].some(s=>actual[1].every((w,j)=>Object.is(w,s*t[4][j]))))otherBit++;
    }''')
a='shiftedMatches:shifted,matched'
assert s.count(a)==1
s=s.replace(a,'shiftedMatches:shifted,shiftExact,otherBit,matched')
print(s,end='')
