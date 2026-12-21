from pathlib import Path
import sys
src,inc=map(Path,sys.argv[1:])
s=src.read_text()
a='oldForms=[]; oldRules=[]; report=[]'
b="        if move:report.append(key+[c['surface'],c['nurbs'],*residual(move)])"
assert s.count(a)==s.count(b)==1
s=s.replace(a,inc.read_text()+'\n'+a+'; rounding=[]')
s=s.replace(b,b+'''
        if move:rounding.append(key+[c['surface'],c['nurbs'],rounding_test(move,next(z['rat'] for z in h['associations'] if z['surface']==c['surface']))])
''')
print(s)
print("""assert len(rounding)==34
print(json.dumps(rounding,sort_keys=True,separators=(',',':')))""")
