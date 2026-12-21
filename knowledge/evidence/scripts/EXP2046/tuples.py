"""Compare nontrivial two-word candidates with independently read style tuples."""
from base64 import b64decode
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json
import re
import struct
import sys

S=Path(sys.argv[1])
mode=sys.argv[2]
assert mode in ('original','net')
sys.path.insert(0,str(S/'EXP550'))
from dimension_style_tails import REL,ENV,string,units_start,lines_end
sys.path.insert(0,str(S/'EXP211'))
from definition import LINE,MGR,line_table,font_table

context={}
src=S/'EXP1217/check_font_gap_packets.py'
text=src.read_text()
a=text.index('REL=')
z=text.index('\ndef pair(')
context['struct']=struct
context['re']=re
exec(compile(text[a:z],str(src),'exec'),context)
fonts=context['fonts']

G=json.load(open(sys.argv[3]))['rows']
want=defaultdict(list)
for row in G:want[row[0],row[1]].append(row)
widths={r[4]-r[3] for r in G}
C=Counter(); hit=Counter(); shape=Counter(); evidence=[]; admitted=set(); critical=set(); small94=[]
probe=struct.Struct('<d')
def guarded(w):
    v=probe.unpack(w)[0]
    return 1e-12<=abs(v)<=1000 and abs(v)!=1
def words(b,offs):
    return tuple(b[q:q+8] for q in offs)
def pair(w):
    return w[0]!=w[1] and all(map(guarded,w))
def add(sample,role,T,scalar):
    scalar[role].update(w for w in sample if guarded(w))
    if pair(sample):T[role].add(sample)

for ln in sys.stdin:
    h,c,x=json.loads(ln)
    ss={i:(n,b64decode(w)) for i,n,w in x}
    defns=[b for n,b in ss.values() if n.lower().endswith('definition')]
    assert len(defns)<=1
    T0=set();S0=set();text0=set()
    if defns:
        b=defns[0]
        a,m=b.find(LINE),b.find(MGR)
        spans=[]
        if m>=0 and b.count(MGR)==1 and b.count(LINE)<=1:
            try:
                L={}
                if a>=0:L=line_table(b,a,m,spans)
                font_table(b,m,c,spans)
            except (AssertionError,ValueError,IndexError,UnicodeError,struct.error):
                C['refusedDefinitionTable']+=1
            else:
                C['typedDefinitionFile']+=1
                for vals in L.values():
                    w=[probe.pack(x) for x in vals]
                    S0.update(v for v in w if guarded(v))
                    T0.update((x,y) for x,y in zip(w,w[1:]) if pair((x,y)))
                text0={b[a:z] for a,z,k in spans if k in ('styleKey','localizedStyleName','fontUseKey','fontStyleKey')}
    for i,(name,b) in ss.items():
        if not re.fullmatch(r'(?:Contents/)?Config-\d+',name,re.I):continue
        batch=want.pop((h,i),[]) if mode=='original' else []
        if mode=='original' and not batch:continue
        lo,hi=b.find(REL),b.rfind(ENV)
        assert mode!='original' or 0<=lo<hi
        F=list(fonts(b,c))
        end_by_pos={z:p for p,z,*_ in F}
        start_by_pos={p:z for p,z,*_ in F}
        if mode=='net':
            for (_,a,*_), (z,_,*_) in zip(F,F[1:]):
                if z-a in widths:
                    batch.append([h,i,c,a,z,'style.fontData','style.fontName',len(b),'Config-N'])
        if not batch:continue
        T=defaultdict(set); scalar=defaultdict(set); lineCopies=set(); unitRecords=defaultdict(list)
        T['definitionLine']=T0
        scalar['definitionLine']=S0
        for j,(p,e,*_) in enumerate(F):
            d=string(b,p,e)[0]
            add(words(b,[d,d+24]),'fontHeightSpacing',T,scalar)
            expected=j>0 and j<=(9 if c==4700 else 10)
            if not expected:continue
            width=50 if c<8000 else 64
            q=units_start(b,p,width)
            if q is not None:
                while q+width<=p:
                    add(words(b,[q+8,q+24]),'unitStepAngle',T,scalar)
                    unitRecords[b[q:q+width]].append(q)
                    q+=width+2
            stop=lines_end(b,e,hi,c)
            if stop:
                q=e
                while q<stop:
                    w=string(b,q,stop)[0]+8
                    lineCopies.add(b[q:w])
                    q=w
        C['ordinaryTypeCheckedStreams']+=1
        C['streamsWithTypedInlineUnits']+=bool(unitRecords)
        C['streamsWithTypedLineSettings']+=bool(lineCopies)
        C['distinctTypedUnitRecordsByStream']+=len(unitRecords)
        C['unitRecordOccurrencesByStream']+=sum(map(len,unitRecords.values()))
        C['distinctTypedLineSettingsByStream']+=len(lineCopies)
        C['typedDistinctNumericTuplesByStream']+=sum(map(len,T.values()))
        for _,_,cc,a,z,*rest in batch:
            assert cc==c and 0<=lo<a<z<hi and rest[-2]==len(b)
            C['selectedWindows']+=1
            C['selectedBytes']+=z-a
            if a not in end_by_pos or z not in start_by_pos:
                C['cannotRejoinStrictFontFlanks']+=1;continue
            C['typedFontFlanks']+=1
            admitted.add(h)
            L=string(b,end_by_pos[a],a)[0]
            R=string(b,z,start_by_pos[z])[0]
            flank={'previousFont':words(b,[L,L+24]),'followingFont':words(b,[R,R+24])}
            own=defaultdict(set,T)
            for k,w in flank.items():own[k]={w} if pair(w) else set()
            if z-a==94:
                w=b[a+12:a+20]
                exact=w in scalar['fontHeightSpacing']
                C['width94Plus12.windows']+=1
                C['width94Plus12.exactTypedFont']+=exact
                C['width94Plus12.matchesPrevious']+=w in flank['previousFont'] and guarded(w)
                C['width94Plus12.matchesFollowing']+=w in flank['followingFont'] and guarded(w)
                C['width94Plus12.eligibleShiftTrials']+=4
                C['width94Plus12.shiftedTypedFont']+=sum(
                    b[a+12+d:a+20+d] in scalar['fontHeightSpacing'] for d in (-4,-2,2,4))
                if exact:
                    critical.add(w)
                    small94.append([h,i,c,a+12,w in flank['previousFont'],w in flank['followingFont']])
            f=b[a:z]
            C['gapsWithTypedInlineUnitComparator']+=bool(unitRecords)
            C['gapsWithTypedLineComparator']+=bool(lineCopies)
            C['wholeLocalLineCopy']+=any(w in f for w in lineCopies)
            for word,origins in unitRecords.items():
                p=f.find(word)
                while p>=0:
                    C['wholeLocalUnitCopy']+=1
                    C['wholeLocalUnitShiftMatch']+=sum(
                       b[a+p+d:a+p+d+len(word)] in unitRecords for d in (-4,-2,2,4)
                       if a<=a+p+d and a+p+d+len(word)<=z)
                    evidence.append([h,i,c,a,z,a+p,'wholeLocalUnitCopy',[len(word),origins],'NoPayload'])
                    p=f.find(word,p+1)
            for p in range(a,z-31):
                xx=struct.unpack_from('<IIdIId',b,p)
                if 1<=xx[0]<=8 and xx[1] in (0,1) and 0<xx[2]<1000 and xx[-1]==0.78539816339745:
                    C['unitPrefixGuard']+=1
                    evidence.append([h,i,c,a,z,p,'unitPrefixGuard',[32],'NoPayload'])
            for m in re.finditer(rb'\xff\xfe\xff',f):
                j=m.start()+a
                item=string(b,j,z)
                if not item or not item[1]:continue
                C['nonemptyCountedStrings']+=1
                q,t=item
                C['typedDefinitionTextAvailable']+=bool(text0)
                C['exactTypedDefinitionText']+=b[j:q] in text0
                C['typedDefinitionTextShifted']+=sum(b[j+d:q+d] in text0 for d in (-4,-2,2,4) if a<=j+d and q+d<=z)
            for p in range(a,z-7):
                w=b[p:p+8]
                if not guarded(w):continue
                for k,V in scalar.items():
                    if w in V:
                        hit[k,'single',z-a,p-a]+=1
                if p+16>z:continue
                Q=(w,b[p+8:p+16])
                if not pair(Q):continue
                C['adjacentDistinctNumericPairs']+=1
                for k,V in own.items():
                    C[k+'.targetPairsChecked']+=bool(V)
                    if Q in V:
                        hit[k,'forward',z-a,p-a]+=1
                        evidence.append([h,i,c,a,z,p,k,'forward',sha256(Q[0]+Q[1]).hexdigest()])
                        for d in (-4,-2,2,4):
                            if a<=p+d and p+d+16<=z:
                                C[k+'.shiftedPairMatch']+=words(b,[p+d,p+d+8]) in V
                    if Q[::-1] in V:
                        hit[k,'reverse',z-a,p-a]+=1
                        evidence.append([h,i,c,a,z,p,k,'reverse',sha256(Q[0]+Q[1]).hexdigest()])
            shape[c,z-a]+=1
if mode=='original':assert not want
C['scopeFiles']=len(admitted)
C['width94Plus12.distinctExactWords']=len(critical)
for row in evidence:
    row.pop()
print(json.dumps(dict(mode=mode,counts=dict(C),matches=[[r,t,w,p,n]for (r,t,w,p),n in sorted(hit.items())],
     bySaveCodeAndGapSize=[[c,w,n]for (c,w),n in sorted(shape.items())],pairWitnesses=sorted(evidence),isolatedWidth94Matches=sorted(small94)),
     sort_keys=True,separators=(',',':')))
