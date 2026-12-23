import base64,collections,hashlib,json,struct,sys
from pathlib import Path
S=Path(sys.argv[1]).resolve()
mode=sys.argv[2]
assert mode in ('original','net')
sys.path.insert(0,str(S/'EXP191'))
from manager import string
d=json.loads(Path(sys.argv[3]).read_text())
W={(h,i):(c,a,z,n)for h,i,c,a,z,_,_,n,_ in d['rows']}if mode=='original' else {}
J=struct.pack('<3H',65535,0,11)+b'uoJournal_c'
empty=bytes.fromhex('fffeff00')
widths={127,165,181,189,193,199,215,219,223}
C=collections.Counter()
by=collections.Counter()
rows=[]
exceptions=[]
def trio(b,p):
    spans=[]
    lengths=[]
    for _ in range(3):
        assert b[p:p+3]==bytes.fromhex('fffeff')
        z,t=string(b,p)
        assert not t or t.isprintable()
        assert b[z:z+2]==bytes(2)
        spans.append([p,z])
        lengths.append(len(t))
        p=z+2
    return spans,lengths
for ln in sys.stdin:
    h,c,rr=json.loads(ln)
    for i,name,v in rr:
        if not name.endswith('Definition'):continue
        if mode=='original' and (h,i) not in W:continue
        b=base64.b64decode(v)
        if b.count(J)!=1:C['badJournalDecl']+=1;continue
        at=b.index(J)+len(J)
        try:a,_=string(b,at)
        except (ValueError,IndexError,UnicodeError,AssertionError,struct.error):C['badJournalString']+=1;continue
        z=len(b);w=z-a
        if mode=='original':
            cc,aa,zz,n=W.pop((h,i));assert (c,a,z,z)==(cc,aa,zz,n)
        C['journal']+=1
        digest=hashlib.sha256(b).hexdigest()
        if w not in widths:
            C['otherWidths']+=1
            try:
                assert b[a+45:a+47]==bytes(2)
                sp,lens=trio(b,a+47)
            except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):sp=lens=[]
            if sp:
                C['otherWideTriple']+=1
                C['otherNonemptyWideTriple']+=any(lens)
            exceptions.append([h,i,c,a,z,digest,sp,lens])
            continue
        C['scope']+=1
        q=b[a:z]
        pat=bytes(2)+(empty+bytes(2))*3
        if q[45:65]!=pat:C['shapeRefused']+=1;continue
        sp,lens=trio(b,a+47)
        assert lens==[0,0,0] and sp==[[a+j,a+j+4]for j in (47,53,59)]
        C['matched']+=1
        shifts=sum(q[45+s:65+s]==pat for s in (-4,-2,2,4))
        C['shifted']+=shifts
        by[c,w]+=1
        rows.append([h,i,c,a,z,digest,sp,shifts])
assert not W
print(json.dumps(dict(counts=C,byCodeWidth=[[*k,n]for k,n in sorted(by.items())],rows=sorted(rows),exceptions=sorted(exceptions)),sort_keys=True,separators=(',',':')))
