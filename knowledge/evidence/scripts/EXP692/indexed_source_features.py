"""Verify earlier named features in the checked one-face references."""
from collections import Counter,defaultdict
from pathlib import Path
import json,sys,struct,re

P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,191,203,268,302,330)]
from arrays import inputs
from feature_nodes import candidates,features_tag,xml
from component_face_spans import WRAPPER
from topology_naming_rows import indexed_seconds

C=Counter();S=defaultdict(list);out=[]
for r in json.load(open(sys.argv[3]))['rows']:
    S[r[0],r[1]].append(r)
M={(r[0],r[1],r[3]):r for r in json.load(open(sys.argv[4]))['rows']}
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
    d,c=f['sha'][:8],f['version']
    kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
    if not kw:continue
    names={(int(n.get('id')),n.get('Name')):n.tag for n in xml(kw) if n.get('id') and n.get('Name')}
    for s in f['streams']:
        i,b=s['id'],s['data']
        W=S[d,i]
        if not W:continue
        try:
            nodes=[(p,k,names[k,n]) for p,z,k,n in candidates(b,features_tag(b)) if (k,n) in names]
            clocks=indexed_seconds(b,c,set(names))
        except (AssertionError,IndexError,KeyError,UnicodeError,ValueError,struct.error):
            nodes=[];clocks={}
            C['noIndexedNodes']+=1
        for r in W:
            at,frame=r[3:5]; ghost=None
            root=at+23
            if b.startswith(WRAPPER,root):off=root+len(WRAPPER)+2
            elif 0x8000<=struct.unpack_from('<H',b,root)[0]<0xffff:off=root+4
            else:off=None
            if off is not None and b[off:off+2]==bytes.fromhex('0200'):
                ghost=struct.unpack_from('<I',b,off+17)[0]
            C['componentWord17Nonzero']+=ghost not in (None,0)
            C['componentWord17Zero']+=ghost==0
            before=[(p,k,cl) for p,k,cl in nodes if p<at]
            after=[(p,k,cl) for p,k,cl in nodes if at<=p<frame]
            C['indexedCutBeforeFrame']+=bool(after)
            current=before[-1] if before else None
            if current:C['receiverContext.'+current[2]]+=1
            g=M.get((d,i,at));hit=bool(g and g[9])
            C['exactFace']+=hit
            name=r[13]
            kind=None;prior=None;date=False
            if name:
                k,sec=name[-2:]
                roots=[t for t in before if t[1]==k]
                C['namedSource']+=bool(roots)
                C['namedSourceWithExactFace']+=bool(roots) and hit
                C['namedSourceWithNoExactFace']+=bool(roots) and not hit
                if len(roots)==1:
                    prior=roots[0]
                    date=sec in clocks.get(k,())
                    C['namedSourceClockMatches']+=date
                    C['namedRole.'+prior[2]]+=1
            out.append([d,i,c,at,frame,ghost,current,after,name,prior,date,hit])
print(json.dumps(dict(counts=C,rows=sorted(out)),indent=2,sort_keys=True))
