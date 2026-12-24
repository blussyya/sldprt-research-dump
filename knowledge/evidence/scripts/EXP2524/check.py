import base64,collections,hashlib,json,math,re,struct,sys
from pathlib import Path
S=Path(sys.argv[1]).resolve()
mode=sys.argv[2]
sys.path.insert(0,str(S/'EXP211'))
from definition import image_transform,line_table,font_table,file_header_strings,LINE,MGR,ENV,BOM,JOURNAL
sys.path.insert(0,str(S/'EXP191'))
from manager import string
sys.path.insert(0,str(S/'EXP1264'))
from check_definition_document_frames import read as read_frame
scope=json.loads(Path(sys.argv[3]).read_text())
W={(h,i):(c,a,z,n)for h,i,c,a,z,_,_,n,_ in scope['rows']}if mode=='original' else {}
NAME=re.compile(rb"\xff\xff\x01\x00([\x06-\x09])\x00(mo(?:ISO|ANSI|GB|DIN|JIS|BSI|GOST)_c)")
DECL=re.compile(rb'\xff\xff[\x00\x01]\x00([\x04-\x40])\x00([A-Za-z][A-Za-z0-9_]+)')
BAD=(AssertionError,IndexError,ValueError,UnicodeError,struct.error,KeyError)
C=collections.Counter()
rows=[]
def root_layout(b,c):
    tr,_,_=image_transform(b,c,[])
    assert tr and b.count(MGR)==1 and b.count(LINE)<=1
    a=tr[-1]
    m=b.index(MGR);l=b.find(LINE)
    stop=l-4 if l>=0 else m
    choices=[q for q in NAME.finditer(b,0,m)if len(q[2])==q[1][0] and q.end()==stop]
    assert len(choices)==1 and a<=choices[0].start()
    z=choices[0].start()
    if l>=0:line_table(b,l,m,[])
    p,n,_=font_table(b,m,c,[])
    return a,z,p,n
def roster(b,h,c,p,n):
    assert n>0 and b.count(ENV)==1 and b.startswith(ENV,p)
    q=p+len(ENV)
    top,headerNames=file_header_strings(h,c)
    stop=b.find(BOM,q)
    if stop>=0:
        assert b.count(BOM)==1 and b.count(JOURNAL)==1 and b.index(JOURNAL)==stop+len(BOM)+18
    else:
        assert b.count(JOURNAL)==1
        stop=b.index(JOURNAL)
    assert q<stop
    rr=[]
    for m in re.finditer(rb'\xff\xfe\xff',b[q:stop]):
        a=q+m.start()
        try:z,name=string(b,a)
        except BAD:continue
        if z<=stop and name in headerNames:rr.append((a,z,name))
    assert len(rr)==n and rr[0][0]==q and len({v[2]for v in rr})==n
    return [(a,z,rr[j+1][0]if j+1<len(rr)else stop)for j,(a,z,_)in enumerate(rr)],top
def has_decl(b,a,z):
    return any(len(m[2])>=m[1][0]for m in DECL.finditer(b[a:z]))
for ln in sys.stdin:
    h,c,rr,_=json.loads(ln)
    data={i:(name,base64.b64decode(v))for i,name,v in rr}
    hd=[(i,b)for i,(n,b)in data.items()if n.endswith('Header2')]
    for i,(name,b)in data.items():
        if not name.endswith('Definition')or mode=='original'and(h,i)not in W:continue
        C['readDefinition']+=1
        if mode=='original':
            cc,lo,hi,n=W.pop((h,i));assert c==cc and len(b)==n
        try:a,z,p,n0=root_layout(b,c)
        except BAD:
            C['rootRefused']+=1
            assert mode=='net'
            continue
        if mode=='original':assert(a,z)==(lo,hi)
        if z-a not in (44,48):
            C['widthRefused']+=1
            assert mode=='net'
            continue
        C['scope']+=1
        target=b[a+2:a+34]
        vals=struct.unpack('<4d',target)
        if b[a:a+2]!=bytes(2) or not all(math.isfinite(v)for v in vals):
            C['tupleRefused']+=1
            continue
        if vals==(0,0,0,1):
            C['defaultRefused']+=1
            continue
        C['nondefault']+=1
        if b[a-32:a]==target:C['nondefaultRootTupleCopies']+=1
        try:
            assert len(hd)==1
            hid,hb=hd[0]
            env,count=roster(b,hb,c,p,n0)
        except BAD:
            C['rosterRefused']+=1
            rows.append([h,i,c,a,z,hashlib.sha256(b).hexdigest(),None,[],[]])
            continue
        C['completeEnvRoster']+=1
        C['headerCountEqualsRoster']+=count==n0
        copies=[]
        checked=set()
        for index,(lo,end,hi) in enumerate(env):
            for k in (51,123):
                u=end+k
                if u+32>hi or b[u-2:u]!=bytes(2) or has_decl(b,end,u):continue
                if b[u:u+32]!=target:continue
                assert u>=end and (u,u+32)not in checked
                checked.add((u,u+32))
                frame=read_frame(b,end+13,hi)
                primary=frame is not None and frame[1]+2==u
                C['primaryFrameBeforeCopy']+=primary
                C['primaryFrameRefused']+=not primary
                if primary:
                    flag,frameEnd,_=frame
                    C['primaryScaleLiteralOne']+=b[frameEnd-8:frameEnd]==struct.pack('<d',1)
                    tr,_,_=image_transform(b,c,[])
                    C['primaryFrameExactRoot']+=b[end+13:frameEnd]==b[tr[0]-4:tr[-1]]
                C['copyOffset'+str(k)]+=1
                C['shiftedSource']+=sum(b[u+d:u+32+d]==target for d in(-4,-2,2,4))
                C['shiftedTarget']+=sum(b[a+2+d:a+34+d]==b[u:u+32] for d in(-4,-2,2,4))
                extension=b[a:z]
                sourceAt=u-2
                limit=min(hi-sourceAt,len(extension))
                match=0
                while match<limit and b[sourceAt+match]==extension[match]:match+=1
                C['extentMatched'+str(match)]+=1
                C['wholeGapMatches']+=match==len(extension)
                C['shiftedExtentSource']+=sum(b[sourceAt+s:sourceAt+39+s]==extension[:39]for s in(-4,-2,2,4))
                C['shiftedExtentTarget']+=sum(b[a+s:a+39+s]==b[sourceAt:sourceAt+39]for s in(-4,-2,2,4))
                copies.append([index,end,hi,u,primary,match])
        allcopies=[m.start()for m in re.finditer(re.escape(target),b)if m.start()!=a+2]
        rejected=[u for u in allcopies if (u,u+32)not in checked]
        C['filesWithCopy']+=bool(copies)
        C['copies']+=len(copies)
        C['unscopedCopies']+=len(rejected)
        C['singleCopy']+=len(copies)==1
        rows.append([h,i,c,a,z,hashlib.sha256(b).hexdigest(),[hid,hashlib.sha256(hb).hexdigest()],copies,rejected])
assert not W
print(json.dumps(dict(counts=C,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
