import base64,hashlib,json,re,struct,sys,collections
from pathlib import Path
S=Path(sys.argv[1]);sys.path.insert(0,str(S/'EXP210'))
from header_logs import read,declare
from manager import headers,manager
U=lambda b,p:struct.unpack_from('<H',b,p)[0]
P=declare('moPart_c'); H=declare('moHeader_c')
mark=re.compile(re.escape(H))
E=(AssertionError,IndexError,KeyError,UnicodeError,ValueError,struct.error,TypeError)
def tests(hd,q,p,e,refs,delta):
    if p<0 or p+e>len(q):return None
    if any(U(q,p+x)!=U(hd,x)+delta for x in refs):return None
    end=0
    for x in refs:
        if hd[end:x]!=q[p+end:p+x]:return None
        end=x+2
    if hd[end:e]!=q[p+end:p+e]:return None
    return True
summary=collections.Counter(); out=[]
for line in sys.stdin:
    fh,c,ns,rs=json.loads(line)
    if not c:continue
    dd={n.lower().split('/')[-1]:(i,h,base64.b64decode(b)) for i,n,h,b in rs}
    Hh=dd.get('header2')
    if not Hh:continue
    hi,hh,hd=Hh
    summary['header']+=1
    try:e,l,logs,fields=read(hd,c)
    except E:summary['headerDeclarationRefused']+=1;continue
    refs=[a for a,z,k in fields if k=='classReference']
    bound=[a for a,z,k in fields if k=='classDeclaration']
    assert all(k>=0 for k in refs)
    sd={n:int(q[1]) for n in dd if (q:=re.fullmatch(r'config-(\d+)',n))}
    summary['samePartConfigScopes']+=len(sd)
    summary['completeParsedHeaders']+=1
    if not refs:continue
    accepted=[];cal=[]
    for n,v in sorted(sd.items(),key=lambda x:x[1]):
        i,dh,d=dd[n]
        tags=[m.start() for m in mark.finditer(d,0,min(len(d),128))]
        q=[]
        if tags:summary['configWithHeaderLiteral']+=1
        for a in tags:
            q.extend([a,t] for t in (0,1,2,3,4) if tests(hd,d,a,e,refs,t))
        owner=[a for a,t in q if t==2 and a==len(P)+4 and d.startswith(P)]
        if not owner:
            if q:cal.append([n,i,q])
            continue
        [a]=owner
        assert not any(tests(hd,d,a+k,e,refs,2) for k in (-4,-2,2,4))
        mh=dd.get(n+'-modelheader')
        tail=d[a+e:a+len(hd)]
        delta=[j+e for j,(x,y) in enumerate(zip(hd[e:],tail)) if x!=y]
        after=U(d,a+e) if a+e+2<=len(d) else None
        saved=U(hd,e) if e+2<=len(hd) else None
        accepted.append([v,i,a,dh,delta,len(tail),len(hd)-e,(after==saved+2 if after is not None and saved is not None else False),
                         None if mh is None else mh[1]==hh,refs,sorted(bound)])
    if not accepted and not cal:continue
    mr=[None,None]
    if 'cmgr'in dd:
        try:mr[0]=[x[3] for x in manager(dd['cmgr'][2])]
        except E:pass
    if 'cmgrhdr2' in dd:
        try:mr[1]=[x[4] for x in headers(dd['cmgrhdr2'][2],c)[0] if x[3]==1]
        except E:pass
    summary['matchedFiles']+=bool(accepted)
    summary['nativeMatchesOnly']+=sum(a[8] is None for a in accepted)
    summary['matchedGeometryConfigurations']+=len(accepted)
    out.append([fh,c,hi,hh,e,l,len(logs),mr,accepted,cal])
print(json.dumps({'counts':summary,'rows':sorted(out)},sort_keys=True,separators=(',',':')))
