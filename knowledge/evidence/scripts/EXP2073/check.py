from pathlib import Path
import sys
S=Path(sys.argv[1]).resolve()
mode=sys.argv[2]
src=S/'EXP2043/check.py'
exec(compile(src.read_text().split('prior={}')[0],str(src),'exec'))
from collections import Counter
import json,lzma
from struct import pack

def fmap(car):
    d=car['scalar']
    if not all(k in d for k in ('pvec','axis','x_axis','radius')):return None
    O,A,X=[tuple(map(q,split(d[k][2])))for k in ('pvec','axis','x_axis')]
    Y=cross(A,X);R=q(d['radius'][2])
    if not dot(A,A)==dot(X,X)==dot(Y,Y)==1 or dot(A,X)!=0 or R<=0:return None
    if not all(sum(x!=0 for x in v)==1 and all(x in (0,1,-1) for x in v)for v in (A,X,Y)):
        return None
    k=cc=F(1)
    if car['type']=='CONE':
        if not all(x in d for x in ('sin_half_angle','cos_half_angle')):return None
        sn,cc=[q(d[x][2]) for x in ('sin_half_angle','cos_half_angle')]
        if not sn or cc<=0:return None
        k=sn/cc
    else:k=F(0)
    return O,A,X,Y,R,k,cc

def tpl(frame,xyz):
    O,A,X,Y,*_=frame
    out=[]
    for D in (X,Y,A):
        k=next(j for j,x in enumerate(D)if x)
        out.append(tuple(sorted((a-O[k])*D[k] for a in cell(xyz[k]))))
    return out

def sect(a,b):
    lo,hi=max(a[0],b[0]),min(a[1],b[1])
    return (lo,hi) if lo<hi else None

def product(a,b):
    v=[x*y for x in a for y in b]
    return min(v),max(v)

def wrapcheck(frame,box,words,model,depth=8):
    if not all(valid(w) for w in words) or abs(q(words[0]))>10000:return 'refused'
    _,_,_,_,R,k,cc=frame
    sc=cc if model=='generator' else F(1)
    u,v=map(cell,words);v=tuple(x*sc for x in v)
    if outside(v,box[2]):return 'axialExcluded'
    Z=sect(v,box[2])
    if Z is None:return 'inconclusive'
    rad=tuple(sorted(R+z*k for z in Z))
    if rad[0]<=0:return 'radiusRefused'
    gg=[ss(*a) for a in box[:2]];rr=(sum(x[0] for x in gg),sum(x[1] for x in gg))
    if outside(rr,ss(*rad)):return 'radialExcluded'
    v0=sum(Z)/2; R0=R+k*v0
    stack=[(u[0],u[1],0)];unk=False
    while stack:
        a,b,d=stack.pop()
        if any(outside(product(x,rad),y)for x,y in zip(trig(a,b),box[:2],strict=True)):continue
        m=(a+b)/2
        if u[0]<m<u[1] and all(strict(product(x,(R0,R0)),y)for x,y in zip(trig(m,m),box[:2],strict=True)):
            return 'strict'
        if d==depth:unk=True
        else:stack.extend(((a,m,d+1),(m,b,d+1)))
    return 'inconclusive' if unk else 'angularExcluded'

base=lzma.decompress((S/'EXP2029/residual.ndjson.xz').read_bytes())
assert sha256(base).hexdigest()==json.load(open(S/'EXP2029/counts.json'))['residualSHA256']
residual={(h,s,f):{p for a,b,k,_ in rr if k=='INTERSECTION_DATA.values' for p in range(a,b)}for h,s,f,rr in map(json.loads,base.splitlines())}
stat=Counter();result=[]
for f in json.load(sys.stdin):
    key=tuple(f[k] for k in ('h','stream','frame'))
    for c in f['curves'] if mode=='original' else convert_net(f):
        if c['kind']!=3 or not c['unique'] or [x[1] for x in c['support']][:1]!=['BLEND_BOUND']:continue
        L=c['carriers'][1]
        if L['type'] not in ('CONE','CYLINDER'):continue
        fr=fmap(L)
        r={'h':key[0],'i':key[1],'frame':key[2],'curve':c['id'],'support':c['support'],'chartId':c['chartId'],'dataId':c['dataId'],
           'unit':fr is not None,'chartRows':c['count'],'expandedDigest':f['expandedDigest'],'streamDigest':f['streamDigest'],
           'data':c['data'][:2],'xyz':c['chart'][:2]}
        result.append(r)
        a,z,D=c['data']; x,y,xyz=c['chart']; n=c['count']
        assert z-a in (16*n,16*(n+1)) and y-x==24*n
        stat['raw rows']+=n
        r['coarseBaselineBytes']=sum(i in residual[key] for i in range(a,z)) if mode=='original' else None
        sd=L['scalar']
        O,A,X=[tuple(map(q,split(sd[j][2])))for j in ('pvec','axis','x_axis')]
        r['rawFrameChecks']={'axisUnit':dot(A,A)==1,'referenceUnit':dot(X,X)==1,'orthogonal':dot(A,X)==0,
                             'rightCrossUnit':dot(cross(A,X),cross(A,X))==1}
        if fr is None: continue
        r['rows']=rows=[]
        m=['axial'] if L['type']=='CYLINDER' else ['axial','generator']
        buf=bytes.fromhex(D)
        for k in range(n):
            uv=split(D[32*k:32*k+32]);point=split(xyz[48*k:48*k+48])
            if not all(valid(w) for w in (*uv,*point)):
                rows.append({'row':k,'refused':'null or nonfinite'})
                continue
            off=a+16*k
            co=[all(j in residual[key] for j in range(off+i,off+i+8))for i in (0,8)] if mode=='original' else None
            box=tpl(fr,point)
            v={'row':k,'off':off,'coarse':co,'predictions':{}}
            for M in m:
                pred={'slot1':wrapcheck(fr,box,uv,M)}
                stat[M+':'+pred['slot1']]+=1
                pred['controls']=[]
                for label,w in [('swap',uv[::-1]),('angleSign',(reverse(uv[0]),uv[1])),('axialSign',(uv[0],reverse(uv[1]))),
                                ('bothSign',tuple(map(reverse,uv)))]+[(d,split(buf[16*k+d:16*k+d+16].hex()))for d in (-4,-2,2,4)if 0<=16*k+d<=len(buf)-16]:
                    pred['controls'].append([label,wrapcheck(fr,box,w,M)])
                v['predictions'][M]=pred
            rows.append(v)
print(json.dumps({'counts':stat,'cases':result},sort_keys=True,separators=(',',':')))
