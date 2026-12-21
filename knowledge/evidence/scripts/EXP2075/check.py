import base64, collections, hashlib, json, re, struct, sys
from pathlib import Path
s=Path(sys.argv[1]); sys.path[:0]=[str(s/f'EXP{i}') for i in (580,191,330)]
from manager import manager,headers
from external_document_spans import read, EXTERNAL, WIDE
E=(AssertionError,IndexError,KeyError,UnicodeError,ValueError,struct.error)
pfx=re.compile(re.escape(EXTERNAL)); marks=re.compile(re.escape(WIDE))
def docs(x,a):
    found={}
    for code in (4400,7000,9000,11000,13000,14000):
        try:h,v,start,inline,q,z,label=read(x,a,code)
        except E:continue
        if len(v)!=2 or len(h)!=2 or any(len(t)!=3 for t in h):continue
        if not v[0].lower().endswith('.sldprt') or not v[1] or not label:continue
        found[(q,z,tuple(v))]=(tuple([*v,label]),((h[0][1],h[0][2]),(h[1][1],h[1][2]),(q,z)))
    return list(found.values())
proof=[]
counts=collections.Counter()
for v in sys.stdin:
    group,h,c,container,scopes,rows=json.loads(v)
    counts[group,'inspected']+=1
    if group=='net' and not 4400<=c<=19000:continue
    ds={name.lower():(i,base64.b64decode(b)) for i,name,b in rows}
    mi,cm=ds['cmgr'];hi,hd=ds['cmgrhdr2']
    try:
        hh,_=headers(hd,c)
        ms=manager(cm)
    except E:
        counts[group,'refusedManager']+=1
        continue
    counts[group,'typedManager']+=1
    hs=collections.defaultdict(list)
    for x in hh:hs[x[4]].append(x[6])
    cfgs=[]
    for i,x in enumerate(ms):
        a,q,e,g,n,*_=x
        z=ms[i+1][0] if i+1<len(ms) else len(cm)
        cfgs.append((a,z,g,hs[g]==[n]))
    lit=collections.defaultdict(list)
    for key,(i,b) in ds.items():
        m=re.fullmatch(r'config-(\d+)(?:-resolvedfeatures)?',key)
        if not m:continue
        for x in pfx.finditer(b):
            for d in docs(b,x.end()):lit[d[0]].append((int(m[1]),i,x.start(),x.end()))
    ml=[]
    for x in pfx.finditer(cm):
        ml.extend((x.start(),d) for d in docs(cm,x.end()))
    seen={}
    for m in marks.finditer(cm):
        x=m.start(); a=x-4
        if a<0:continue
        t,u=struct.unpack_from('<HH',cm,a)
        if not 32768<=t<65535 or not u or u>=65535:continue
        for d in docs(cm,a+2):
            if d[1][0][0]!=x:continue
            k,rr=d;z=rr[-1][-1]
            use=next((g for f,j,g,ok in cfgs if f<=a<z<=j and ok),None)
            if use is None:continue
            prev=[(p,y) for p,y in ml if p<a and any(f<=p<j and use==g and ok for f,j,g,ok in cfgs)]
            cmown=[(use,mi,p,p+len(EXTERNAL)) for p,y in prev if y[0]==k]
            opts=lit.get(k,[])+cmown
            same=[r for r in opts if r[0]==use]
            if not same and not opts:continue
            if not prev and not any(r[0]==use for r in opts):continue
            shifts=[]
            for shift in (-4,-2,2,4):
                if any(y[0]==k for y in docs(cm,a+2+shift)):shifts.append(shift)
            v=[a,z,use,rr,same,opts,prev[-1][0] if prev else -1,shifts,bool(k[-1])]
            if a in seen:assert seen[a]==v
            seen[a]=v
    if seen:proof.append([group,h,c,container,mi,hashlib.sha256(cm).hexdigest(),[seen[a] for a in sorted(seen)]])
print(json.dumps({'counts':[[*k,n] for k,n in sorted(counts.items())],'rows':sorted(proof)},sort_keys=True,separators=(',',':')))
