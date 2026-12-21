"""Materialize the same residual intervals that EXP1779 counted."""
from pathlib import Path
import runpy
import sys

output=Path(sys.argv.pop(1))
source=Path(sys.argv[1])/'EXP1779/extend.py'
old_run=runpy.run_path
def run(which,*,run_name=None):
    p=Path(which)
    if p.name!='project_residual.py':return old_run(which,run_name=run_name)
    text=p.read_text()
    a='        n=0;j=0;frame_total=0'
    b='            remains=z-a-reduced'
    c='        assert n==used and p[\'coarseLeft\']-n==frame_total'
    assert all(text.count(q)==1 for q in (a,b,c))
    text=text.replace(a,a+'\n        retained=[]')
    block="""            cursor=a
            for x,y,_ in adds[j:m]:
                if cursor<min(x,z):
                    retained.append([cursor,min(x,z),slot,kind])
                cursor=max(cursor,min(y,z))
            if cursor<z:
                retained.append([cursor,z,slot,kind])
"""
    text=text.replace(b,block+b)
    text=text.replace(c,"""        assert sum(z-a for a,z,*_ in retained)==frame_total
        sink.write(json.dumps([*k,retained],separators=(',',':'))+'\\n')
"""+c)
    with output.open('x') as f:
        exec(compile(text,str(p),'exec'),dict(__name__='__main__',__file__=str(p),sink=f))
    return {}
runpy.run_path=run
exec(compile(source.read_text(),str(source),'exec'),dict(__name__='__main__',__file__=str(source)))
