"""Compare SWIFT folder-relative words with independently parsed save history."""
import base64
from collections import Counter
import hashlib
import json
import struct
import sys

def u(b,p):
    return struct.unpack_from('<I',b,p)[0]

def literal_or_short(b,p):
    if b[p:p+2]==b'\xff\xff':
        n=struct.unpack_from('<H',b,p+4)[0]
        return p+6+n
    assert b[p+1]&128
    return p+2

def history(b):
    assert b[6:24]==b'moVersionHistory_c'
    p=literal_or_short(b,0)
    n=u(b,p)
    assert 0<n<1000
    p+=4
    rows=[]
    for _ in range(n):
        t=u(b,p+6)
        p+=10
        if b[p]==255:
            assert b[p:p+3]==b'\xff\xfe\xff'
            p+=4+2*b[p+3]
        else:
            p+=1+b[p]
        v=u(b,p)
        p=literal_or_short(b,p+4)
        k=u(b,p)
        assert k<100
        words=[u(b,p+4+4*j) for j in range(k)]
        p+=4+4*k
        rows.append((v,t,words))
    return rows

W={}
for cohort,path in zip(('original','net'),sys.argv[1:]):
    for r in json.load(open(path))['rows']:
        W[r['h']]=cohort,r
C={n:Counter() for n in ('original','net')}
rows=[]
for line in sys.stdin:
    h,c,rs=json.loads(line)
    if h not in W:
        continue
    cohort,q=W.pop(h)
    T=C[cohort]
    if not q['folder']:
        T['noFolder']+=1
        continue
    b=next(base64.b64decode(v) for i,n,v in rs if i==q['s'] and n.startswith('SWIFT/'))
    assert hashlib.sha256(b).hexdigest()==q['digest']
    p=q['folder'][-1]+57
    hist=history(next(base64.b64decode(v) for _,n,v in rs if n.endswith('History')))
    val,word=u(b,p),u(b,p+12)
    selected=[j for j,(v,t,w) in enumerate(hist) if v==val]
    same_time=[j for j in selected if hist[j][1] and word==hist[j][1]]
    same_full=[j for j in selected if word in hist[j][2]]
    same_low=[j for j in selected if word&0xffffff in [x&0xffffff for x in hist[j][2]] and word&0xffffff]
    dates={x&0xffffff for j in selected for x in hist[j][2]}-{0}
    T['shiftedLowDate']+=sum((u(b,p+12+d)&0xffffff) in dates for d in (-4,-2,2,4))
    T['lowDateDifferentReleaseOnly']+=bool(not same_low and any(word&0xffffff in [x&0xffffff for x in w] for j,(v,t,w) in enumerate(hist) if j not in selected))
    T.update(['folder','release'] if selected else ['folder'])
    for nm,cond in (
        ('time',same_time),('fullDate',same_full),('lowDate',same_low),
        ('notLatestRelease',val!=c),('notFirst',0 not in selected),
        ('notLast',len(hist)-1 not in selected),
        ('notCreation',not any(hist[i][2] and hist[i][2][0]>>24==1 for i in selected)),
        ('zeroTime',word==0),
    ):
        T[nm]+=bool(cond)
    sh=[(d,u(b,p+d) in {v for v,_,_ in hist},sum(u(b,p+12+d)==hist[j][1] and hist[j][1]!=0 for j in selected)) for d in (-4,-2,2,4)]
    T['shiftedRelease']+=sum(x[1] for x in sh)
    T['shiftedTime']+=sum(x[2] for x in sh)
    rows.append([cohort,h,q['s'],c,len(b),p,val,len(hist),selected,same_time,same_full,same_low,sh])
assert not W
print(json.dumps(dict(counts=C,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
