from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
a='checks=[]'
b="        if grid is not None:"
assert s.count(a)==s.count(b)==1
s=s.replace(a,a+'\ncurvatureInput={}')
s=s.replace(b,b+"\n            curvatureInput[a['h'],a['stream'],a['frame'],c['nurbs']]=grid")
print(s)
print(Path(sys.argv[2]).read_text())
