"""Check full Definition font records and the independently typed drafting class."""
from base64 import b64decode
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,re,struct,sys

S,D,mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
original=mode=='original'
sys.path.insert(0,str(S/'EXP211'))
from definition import MGR,font_table
P=S/'EXP1217/check_font_gap_packets.py'
text=P.read_text(); ctx={'struct':struct,'re':re}
exec(compile(text[text.index('REL='):text.index('\ndef main(')],str(P),'exec'),ctx)
fonts,pair=ctx['fonts'],ctx['pair']
G=json.loads((D/'scope.json').read_bytes())['rows']
A=json.loads((D/'drafting-scope.json').read_bytes())['rows']
widths={r[4]-r[3]for r in G}
draftWidths={r[4]-r[3]for r in A}
fontScope,draftScope=defaultdict(list),defaultdict(list)
if original:
    for r in G:fontScope[r[0],r[1]].append(r)
    for r in A:draftScope[r[0],r[1]].append(r)
def load(p):return json.loads(lzma.decompress(p.read_bytes()))
FN='original' if original else 'net'
DF={r['file']:r for r in load(S/'EXP1580'/f'drafting-{FN}.json.xz')['rows']}
b=S/'EXP1593'
net=b''.join((b/f'net.part0{i}.xz').read_bytes()for i in (0,1))
f=lzma.decompress((b/'original.json.xz').read_bytes() if original else net)
CF={(r['h'],r['i'],r['end']):r for r in json.loads(f)['rows'] if r['hit']}
if not original:
    for r in CF.values():
        a,z=r['end'],r['z']
        if z-a in draftWidths:
            draftScope[r['h'],r['i']].append([r['h'],r['i'],r['c'],a,z])
C=Counter(); codes=Counter(); files=set(); envFiles=set(); rows=[]
expected={'ANSI':0,'ISO':1,'DIN':2,'JIS':3,'BSI':4,'GOST':5,'GB':6}
def table(data,c):
    records=[]
    if data.count(MGR)!=1:return records
    spans=[]
    try:font_table(data,data.index(MGR),c,spans)
    except (AssertionError,ValueError,IndexError,UnicodeError,struct.error):return records
    for j,(p,z,k) in enumerate(spans):
        if k!='fontUseKey':continue
        if j+3>=len(spans):continue
        t,w,l=spans[j+1]
        u,v,m=spans[j+2]
        y,e,n=spans[j+3]
        assert (l,m,n) in (('classDeclaration','fontStyleKey','fontWordsUnknown'),('classReference','fontStyleKey','fontWordsUnknown'))
        assert z==t and w==u and v==y
        a,b=data[p:z],data[u:v]
        if not a[3] or not b[3] or a==b:continue
        records.append((a,b,data[y:e]))
    return records

def candidates(b,a,z):
    out={}
    for hit in re.finditer(rb'\xff\xfe\xff',b[a:z]):
        p=a+hit.start()
        if p+4>z or not 0<b[p+3]<255:continue
        q=p+4+2*b[p+3]
        if q>z:continue
        try:s=b[p+4:q].decode('utf-16le')
        except UnicodeError:continue
        if s.isprintable():out[p]=(q,b[p:q])
    return out

pairs=defaultdict(Counter); length=Counter(); draftTypes=Counter()
for line in sys.stdin:
    h,c,ss=json.loads(line)
    defs=[(i,b64decode(x))for i,n,x in ss if n.lower().endswith('definition')]
    env=DF.get(h)
    records=[]
    if len(defs)==1:
        i,b=defs[0]
        records=table(b,c)
        if env:
            assert env['stream']==i and env['code']==c
            assert b[env['at']+6:env['end']].decode()==env['standardClass']
    for i,n,d in ss:
        if not re.fullmatch(r'(?:Contents/)?Config-\d+',n,re.I):continue
        b=b64decode(d)
        D0=draftScope.pop((h,i),[])
        if original:
            windows=fontScope.pop((h,i),[])
        else:
            ff=fonts(b,c)
            windows=[[h,i,c,a,z-12] for (_,a,*_), (z,_,*_) in zip(ff,ff[1:])
                     if z-12-a in widths and pair(b,z-12,z) is not None]
        if not windows and not D0:continue
        ff=fonts(b,c)
        bounds={(a,z-12)for (_,a,*_), (z,_,*_) in zip(ff,ff[1:])if pair(b,z-12,z) is not None}
        for key,w in [('fonts',windows),('drafting',D0)]:
            for _,_,cc,a,z,*_ in w:
                assert cc==c and a<=z<=len(b)
                C[key+'Windows']+=1
                C[key+'Bytes']+=z-a
                if key=='fonts' and (a,z)not in bounds:
                    C['fontFlanksRefused']+=1;continue
                if key=='drafting':
                    q=CF[h,i,a]
                    assert q['digest']==sha256(b).hexdigest()
                    if env:
                        envFiles.add(h)
                        k=env['standardClass'][2:-2]
                        draftTypes[k]+=1
                        C['draftingOwnDefinitionClass']+=q['value']==expected[k]
                        for p in range(a,min(z-3,a+256)):
                            x=struct.unpack_from('<I',b,p)[0]
                            pairs[p-a][k]+=x==expected[k]
                            length[p-a]+=1
                files.add(h);codes[c]+=1
                C[key+'FontRecordsAvailable']+=bool(records)
                W=candidates(b,a,z)
                C[key+'CountedText']+=len(W)
                if W:
                    C[key+'CountedTextWithDefinition']+=len(W)*bool(records)
                for p,(q,u) in W.items():
                    for width in (0,2):
                        if width and not 0x8000<=int.from_bytes(b[q:q+width],'little')<65535:continue
                        if q+width not in W:continue
                        e,v=W[q+width]
                        C[key+'CountedPairs']+=1
                        for src,dst,words in records:
                            direct=(u,v)==(src,dst)
                            reverse=(u,v)==(dst,src)
                            if direct or reverse:
                                C[key+'FontPairDirect']+=direct
                                C[key+'FontPairReversed']+=reverse
                                C[key+'CompleteDefinitionFontEntry']+=direct and e+len(words)<=z and b[e:e+len(words)]==words
                                rows.append([h,i,c,p,e,int(direct),int(reverse),e+len(words)<=z])
assert not fontScope and (not original or not draftScope)
rank=[[p,length[p],sum(v.values()),sorted(v.items())]for p,v in sorted(pairs.items())]
print(json.dumps(dict(mode=mode,counts=dict(C),codes=dict(codes),files=len(files),typedDraftingFiles=len(envFiles),
                      typedDraftingClass=dict(draftTypes),sameDefinitionClassReads=rank,rows=sorted(rows)),
                      sort_keys=True,separators=(',',':')))
