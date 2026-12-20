"""Locate stamp-relative header tail variants and compare independently typed words."""
import base64
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

S=Path(sys.argv[1])
sys.path.insert(0,str(S/'EXP210'))
from header_logs import read

U=lambda b,p:struct.unpack_from('<I',b,p)[0]
C=Counter()
V=Counter()
W=Counter()
rows=[]
forms=Counter()
for line in sys.stdin:
    q=json.loads(line)
    c=q['code']
    s=q.get('stamps')
    if not s or not s[0] or not s[2]:continue
    scope=q['sel']
    group=q['group']
    for cfg,text in [[-1,q.get('head')],*q['models']]:
        if not text:continue
        b=base64.b64decode(text)
        try:
            e,*_=read(b,c)
        except (AssertionError,IndexError,ValueError,UnicodeError,KeyError,struct.error):
            continue
        p=[j for j in range(e,min(len(b)-15,e+512)) if U(b,j)==s[2] and U(b,j+12)==s[0]]
        if len(p)!=1:continue
        a=p[0]+16
        tail=b[a:]
        primary=cfg==-1
        if primary:
            for j in range(32,min(70,len(tail)-71)):
                vv=struct.unpack_from('<9d',tail,j)
                if all(math.isfinite(t) and (t==0 or 1e-15<=abs(t)<=10000)for t in vv) and sum(t!=0 for t in vv)>=3:
                    V[group,j]+=1
        options=[('release',c),('buildStamp0',s[0]),('buildStamp8',s[2])]
        if s[1]:options.append(('configurationStamp',s[1]))
        if (t:=scope['selected'] if primary else cfg):options.append(('numericConfiguration',t))
        match=[]
        for j in range(len(tail)-3):
            flags=[name for name,v in options if U(tail,j)==v]
            if not flags:continue
            match.append([j,flags])
            if primary:
                for name in flags:W[group,j,name]+=1
        boxes=[]
        for j in (36,38,40,42,44,46,48):
            if j+80>len(tail):continue
            vv=struct.unpack_from('<10d',tail,j)
            if not all(math.isfinite(x) and (x==0 or 1e-100<abs(x)<1e5) for x in vv):continue
            widths=[vv[3+i]-vv[6+i] for i in range(3)]
            if not all(w>=0 for w in widths) or max(widths)<=1e-10:continue
            dc=math.hypot(*(vv[i]-(vv[3+i]+vv[6+i])/2 for i in range(3)))
            dr=abs(vv[9]-math.hypot(*widths)/2)
            if max(dc,dr)>1e-9:continue
            boxes.append([j,dc,dr])
            forms[group,primary,j]+=1
        C[group,primary,len(tail)]+=1
        rows.append(dict(h=q['h'],c=c,cfg=cfg,scope=scope['selected'],g=group,after=a,
                         length=len(tail),match=match,boxes=boxes,digest=hashlib.sha256(b).hexdigest()))
fmt=lambda d:sorted([list(k)+[n]for k,n in d.items()],key=lambda x:(-x[-1],x[:-1]))
print(json.dumps(dict(lengths=fmt(C),boxForms=fmt(forms),floatRuns=fmt(V),wordMatch=fmt(W),rows=sorted(rows,key=lambda r:(r['h'],r['cfg']))),
                 sort_keys=True,separators=(',',':')))
