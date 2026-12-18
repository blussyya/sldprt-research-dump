"""EXP-801. Locate the older relation start at the checked display boundary."""
from collections import Counter
import json
import struct
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP800'))
from read_embedded_relation_tables import arrays,inputs,ranges,read_groups,recover,shapes


def main(root,maps,dest):
    f=next(f for f in inputs(root,maps) if f['sha'][:8]=='300f9732')
    d=f['sha'][:8]
    assert f['version']==7000
    T=Counter()
    out=[]
    fields=[]
    for i,a,z in ((24,267755,270369),(38,270449,273063)):
        b=next(s['data'] for s in f['streams'] if s['id']==i)
        matches=[]
        for off in range(0,82,2):
            if b[a:a+off]!=bytes(off):
                break
            try:
                g=read_groups(b,a+off,7000,z)
            except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):
                T['otherStartsRejected']+=1
            else:
                matches.append((off,g))
        (off,g),=matches
        assert off==8 and tuple(len(r) for _,_,r in g)==(19,6,11)
        assert {w for _,_,r in g for _,_,_,w,_,_ in r}=={2,3}
        A=list(arrays(b,7000))
        E,_=recover(b,7000,A)
        prior=max((r for r in A+[s[0] for s in E] if r[1]<a),key=lambda r:r[1])
        chk=shapes(b,prior,g)
        assert chk['axisMatched']==7 and chk['axisTested']==11
        T.update(chk)
        T['relations']+=36
        B=ranges(d,i,a+off-32,z,g)
        B[0][2]=a
        assert B[0][3]==a+8
        fields.extend(B)
        out.append([i,a,z,off,prior[:2],chk])
    assert T['relations']==72
    dest.write_text(json.dumps(dict(id=d,save=7000,counts=T,rows=out,fields=sorted(fields)),
                               indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
