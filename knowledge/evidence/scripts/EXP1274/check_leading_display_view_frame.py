"""Read the leading font-to-view transform and compare it to the copied root."""
from collections import Counter
import json
import lzma
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP1273'))
from check_display_view_lists import BAD,D,I,M,SHIFT,XYZ,inputs,orthogonal,scopes


def read(b,a,z):
    if not 0<=a<a+33<=z<=len(b):
        return None
    flag=b[a]
    if flag not in (0,1):
        return None
    p=a+1+72*flag
    if p+32>z:
        return None
    R=M.unpack_from(b,a+1) if flag else I
    if not orthogonal(R) or XYZ.unpack_from(b,p)!=(0.,0.,0.) or D.unpack_from(b,p+24)[0]!=1.:
        return None
    return flag,p,p+32


def run(root,maps,selection,out):
    S={}
    if selection.name!='-':
        for h,c,i,a,z in json.loads(lzma.decompress(selection.read_bytes())):
            S.setdefault(h,[]).append((i,a,z))
    C=Counter()
    rows=[]
    seen=set()
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        if h in seen:
            continue
        seen.add(h)
        check=S.pop(h,()) if selection.name!='-' else scopes(f)
        if not check:
            continue
        data={s['id']:s['data'] for s in f['streams'] if s['type']=='DisplayLists'}
        for i,a,z in check:
            b=data[i]
            C['scope']+=1
            found=read(b,a,z)
            if not found:
                continue
            flag,p,q=found
            C['valid']+=1
            C['storedRotation']+=flag
            C['controlsShiftSameCompleteRead']+=sum(read(b,a+d,z)==found for d in SHIFT)
            C['controlsShiftAnyFrame']+=sum(read(b,a+d,z) is not None for d in SHIFT)
            C['storedRotationEqualsRoot']+=bool(flag and b[a+1:p]==b[z:z+72])
            C['sixBytesBetweenFrameAndRoot']+=z-q==6
            rows.append(dict(file=h,code=c,stream=i,at=a,vectorAt=p,end=q,root=z,hasRotation=bool(flag)))
    assert not S
    out.write_text(json.dumps(dict(totals=C,rows=sorted(rows,key=lambda r:(r['file'],r['stream'],r['at']))),
                              sort_keys=True,separators=(',',':'))+'\n')
    print(C)


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
