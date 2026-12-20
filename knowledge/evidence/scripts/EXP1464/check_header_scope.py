import base64, collections as C, json, sys
from pathlib import Path

s=Path(sys.argv[1])
sys.path.insert(0,str(s/'EXP210'))
from header_logs import read

def bounds(b,c):
    try:
        end,logs,_,ranges=read(b,c)
        return logs,end,ranges
    except (AssertionError,IndexError,ValueError,UnicodeError,KeyError,__import__('struct').error):
        return None

def prefix(a,b):
    for i,(x,y) in enumerate(zip(a,b)):
        if x!=y: return i
    return min(len(a),len(b))

rows=[]
counts=C.defaultdict(C.Counter)
for line in sys.stdin:
    q=json.loads(line)
    h,g,c,s0=q['h'],q['group'],q['code'],q['sel']
    k=counts[g]
    k['files']+=1
    if not q.get('head') or not q['models']:
        k['noHeaderPair']+=1
        continue
    b=base64.b64decode(q['head'])
    left=bounds(b,c)
    zz=left[0] if left else None
    def without_path(blob,w):
        if w is None: return None
        a,z,k=w[2][-1]
        assert k=='fileDefinitionString'
        return blob[:a]+blob[z:]
    base=without_path(b,left)
    path_only=[]
    first_difference=[]
    typed_suffix=[]
    models=[]
    for i,data in q['models']:
        m=base64.b64decode(data)
        right=bounds(m,c)
        z=right[0] if right else None
        p=prefix(b,m)
        mm=without_path(m,right)
        if base is not None and mm==base and m!=b: path_only.append(i)
        suf=prefix(b[::-1],m[::-1])
        if p<min(len(b),len(m)):
            kind=lambda w: next((k for a,z,k in w[2] if a<=p<z),'afterExternalString') if w else 'unparsed'
            off=lambda w:p-w[1] if w else None
            q0=min(suf,min(len(b),len(m))-p)
            from header_logs import string
            if left and right and p>=left[1] and p>=right[1]:
                for shift in range(0,12):
                    a,t=left[1]+shift,right[1]+shift
                    if b[a:a+3]!=b'\xff\xfe\xff' or m[t:t+3]!=b'\xff\xfe\xff': continue
                    try: z0,_=string(b,a); z1,_=string(m,t)
                    except (AssertionError,IndexError,ValueError,UnicodeError,__import__('struct').error): continue
                    if not (a<=p<z0 and t<=p<z1): continue
                    same=b[:a]+b[z0:]==m[:t]+m[z1:]
                    typed_suffix.append([i,shift,z0-a,z1-t,same])
            first_difference.append([i,p,kind(left),kind(right),off(left),off(right),len(b)-q0-p,len(m)-q0-p,
                 ])
        fraction=(p+min(suf,min(len(b),len(m))-p))/max(len(b),len(m))
        models.append([i,z,p,len(m),b==m,fraction])
    exact=[x[0] for x in models if x[4]]
    assert sorted(exact)==s0['matching']
    log=[i for i,z,p,*_ in models if zz and zz==z and p>=zz]
    shifted={d:[i for i,z,p,*_ in models if zz and zz==z and p>=zz+d]for d in (2,4,32,64)}
    unique=sorted(i for i,*_,score in models if score==max(x[-1] for x in models))
    active=s0['active']
    stamp=s0['stamps']
    agreement=len(active)==1 and active==stamp and active[0]==s0['cmgrFirst'] and s0['managerRosterAgrees']
    if not exact:
        k['noExactWithCopies']+=1
        k['onlyFileDefinitionDiff']+=len(path_only)==1
        k['onlyFileDefinitionDiffWrong']+=len(path_only)==1 and agreement and path_only!=active
        k['noExactLogUnique']+=len(log)==1
        k['noExactLogMultiple']+=len(log)>1
        k['noExactCheckedUnique']+=agreement and len(log)==1 and log==active
        k['noExactWrongUnique']+=agreement and len(log)==1 and log!=active
        k['noExactLogMiss']+=agreement and active[0] not in log
        k['noExactClosenessWrongUnique']+=agreement and len(unique)==1 and unique!=active
    if len(models)>1:
        k['multipleNamedModelHeaders']+=1
        k['multipleNoExact']+=not exact
        k['multipleLogTie']+=len(log)>1
        k['multipleClosenessWrongUnique']+=agreement and len(unique)==1 and unique!=active
    rows.append([h,g,c,s0['selected'],active,stamp,agreement,zz,len(b),models,exact,log,unique,shifted,path_only,first_difference,typed_suffix])
print(json.dumps({'counts':counts,'rows':sorted(rows)},separators=(',',':'),sort_keys=True))

