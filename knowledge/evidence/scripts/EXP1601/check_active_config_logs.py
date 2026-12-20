"""Test whether embedded configuration logs distinguish saved native alternatives."""
import base64
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

S=Path(sys.argv[1])
sys.path[:0]=[str(S/'EXP221')]
from config_headers import embedded, declare, read

W={r['h']:r for r in json.load(open(sys.argv[2]))['rows']}
C={}
out=[]
SHIFT=(-4,-2,2,4)
fail=(AssertionError,IndexError,UnicodeError,struct.error,ValueError,KeyError)
def only_logs(q):
    return [(w,n,tuple(tuple(t[1:]) for t in s))for w,n,s in q]
def digest(q):
    return hashlib.sha256(json.dumps(q,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
for line in sys.stdin:
    h,c,data=json.loads(line)
    q=W[h]
    sel=q['sel']
    ids=sel['ids']
    active=sel['selected']
    g=q['group']
    D={n.split('/')[-1]:base64.b64decode(v)for i,n,v in data}
    T=C.setdefault(g,Counter())
    T['fixtures']+=1
    global0=None
    if 'Header2' in D:
        try:global0=only_logs(read(D['Header2'],c)[2])
        except fail:pass
    if global0 is not None:T['globalHeaderParsed']+=1
    matches=[]
    companions=[]
    for cfg in ids:
        b=D.get('Config-'+str(cfg))
        if not b:
            companions.append(dict(cfg=cfg,status='ordinaryAbsent'));continue
        k=declare('moHeader_c')
        starts=[m.start()for m in re.finditer(re.escape(k),b[:70])]
        if len(starts)!=1:
            companions.append(dict(cfg=cfg,status='noUniqueEmbeddedClass',count=len(starts)));continue
        a=starts[0]
        try:p,_,logs,_,_=embedded(b,a)
        except fail:
            companions.append(dict(cfg=cfg,status='embeddedParseRefusal',offset=a));continue
        shifts=[]
        for d in SHIFT:
            try:embedded(b,a+d)
            except fail:continue
            shifts.append(d)
        shiftTag=False
        try:embedded(b,a,shift=0);shiftTag=True
        except fail:pass
        same=global0 is not None and bool(global0) and logs==global0
        if same:matches.append(cfg)
        comps=dict(cfg=cfg,status='parsed',span=[a,p],logs=len(logs),same=same,sameCount=global0 is not None and len(logs)==len(global0),
                   embeddedHash=digest(logs),shifted=shifts,unshiftedTag=shiftTag)
        companions.append(comps)
    states=len([p for p in companions if p['status']=='parsed'])
    multi=len(ids)>1
    T['multi']+=multi
    T['allCompanionsReadable']+=multi and states==len(ids)
    T['noEmbeddedCompanions']+=states==0
    T['uniqueCorrect']+=multi and matches==[active]
    T['activeWithSiblingsTie']+=multi and active in matches and len(matches)>1
    T['differentUnique']+=multi and len(matches)==1 and matches[0]!=active
    T['noMatch']+=multi and not matches
    out.append(dict(h=h,c=c,group=g,sel=active,why=sel['why'],ids=ids,exactHeaderMatches=sel['matching'],
                    sameSavedStamp=sel['stamps'],nearVertices=q.get('vertexCompare'),matches=matches,
                    header=digest(global0) if global0 is not None else None,companions=companions))
print(json.dumps(dict(counts=C,rows=sorted(out,key=lambda x:x['h'])),sort_keys=True,separators=(',',':')))
