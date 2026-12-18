"""EXP-837. Verify split selection layouts and the placements used by their source curves."""
from collections import Counter
import json
import math
import re
import struct
import sys
from pathlib import Path

B=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(B/f'EXP{i}') for i in (815,406,192)]
from read_revolved_controls import inputs,planes,tag,features_tag,candidates,xml
from verify_template_radii import read_parameter
from broader_sketch_arrays import broad
from virtual import point_segment_options,walk

TYPE=re.compile(rb'\xff\xff..\x0e\0su_CDWordArray',re.S)
CASES={
    '68faf799':(17,26,25,9085,15596,13269),
    '9fb2105a':(9,34,33,12119,19419,16924),
    '4803f393':(9,758,752,878774,889935,888030),
    'd77ec77a':(9,212,200,163018,183188,180849),
    'daa6e9e9':(10,356,349,74777,129639,100764)}
TOL=1e-9


def halves(b,p,k):
    return struct.unpack_from(f'<{k}H',b,p)


def core(b,p):
    if p<0 or p+2>len(b):
        return None
    L,=halves(b,p,1)
    if not 2<=L<=2000:
        return None
    a=p+2
    if not TYPE.match(b,a):
        return None
    a+=20
    k,=halves(b,a,1)
    if not 1<=k<=100 or a+4*k+4>len(b):
        return None
    ref,=halves(b,a+2+4*k,1)
    if not 0x8000<=ref<0xffff:
        return None
    return scan(b,p,L,ref,True)


def scan(b,start,count,ref,literal=False):
    at=start+2
    W=[]
    for j in range(count):
        p=at
        if literal and j==0:
            if not TYPE.match(b,p):
                return None
            at+=20
        else:
            if at+2>len(b) or halves(b,at,1)!=(ref,):
                return None
            at+=2
        if at+2>len(b):
            return None
        k,=halves(b,at,1)
        d=at+2
        end=d+4*k
        if not 1<=k<=100 or end>len(b):
            return None
        W.append((p,at,d,end,struct.unpack_from(f'<{k}I',b,d)))
        at=end
    if at+2+2*count>len(b) or halves(b,at,1)!=(count,) or not set(b[at+2:at+2+2*count])<={0,1}:
        return None
    return (at,ref,W)


def check_profile(f,S,case,raw,emit):
    i,owner,sketch,a,listAt,frameAt=case
    b,c=S['data'],f['version']
    flagsAt,ref,words=raw
    kw=next(q for q in f['streams'] if q['type'] in ('KeyWords','KeyWords__ZLB'))
    N={(int(x.get('id')),x.get('Name')):x.tag for x in xml(kw) if x.get('id') and x.get('Name')}
    G=[(p,i,N[i,k]) for p,z,i,k in candidates(b,features_tag(b)) if (i,k) in N]
    left=max(q for q in G if q[0]<a)
    right=max(q for q in G if q[0]<listAt)
    assert left[1:]==(sketch,'Sketch') and right[1:]==(owner,'Feature') and frameAt<right[0]
    allKeys={x for *_,keys in words for x in keys}
    if c==4700:
        O=point_segment_options(b,c)
        (end,points),=walk(b,O,a+4,6,'point')
        (last,lines),=[(p,L) for p,L in walk(b,O,end+6,3,'line') if b[p:p+12]==bytes(12)]
        assert last==10798 and halves(b,a,1)==(6,) and halves(b,end,1)==(3,)
        arcs=[]
    else:
        A=next(q for q in broad(b,c) if q[0]==a)
        points=A[2]
        lines,arcs=A[3][:2]
    XY=[struct.unpack_from('<2d',b,r[3]+2) for r in points]
    profile=[]
    for kind,L in enumerate((lines,arcs)):
        for q in L:
            P=struct.unpack_from('<I',b,q[1])[0]
            l,r,on=halves(b,q[3],3)
            if P not in allKeys or on!=1:
                continue
            ctr=halves(b,q[2],1)[0] if kind else None
            assert max(l,r,ctr or 0)<len(XY)
            profile.append([P,XY[l],XY[r],XY[ctr] if kind else None])
    valid={q[0] for q in profile}
    expected={26:{5},34:{5},758:{1},212:{1,2,3,4},356:{1}}[owner]
    assert valid==expected and len(profile)==len(valid)
    unknown=allKeys-valid
    assert unknown==(set(range(2,12)) if owner==356 else set())
    assert allKeys==valid or owner==356

    # The source and target planes need not use the same in-plane axes.
    I=next(q for q in f['streams'] if q['name']==S['name'].rsplit('-',1)[0]+'-LWDATA')
    P=planes(I,c)
    other=None
    if owner in (26,34):
        decl=tag('moFaceRefPlnData_c')
        assert b[frameAt-len(decl):frameAt]==decl
        q=struct.unpack_from('<6dB',b,frameAt)
        assert q==(0.,0.,.01,0.,0.,1.,0)
        M=P[2][2]
        T=struct.unpack_from('<3d',b,frameAt+49)
        h=13827 if owner==26 else 17554
        assert T==(0.,0.,-.01) and struct.unpack_from('<3d',b,h)==T
        assert struct.unpack_from('<I',b,h+69)[0]==4
        other=P[4][2]
        emit(frameAt,frameAt+24,'sourceOrigin')
        emit(frameAt+24,frameAt+48,'sourceNormal')
        emit(frameAt+48,frameAt+49,'sourceNoRotation')
        emit(frameAt+49,frameAt+73,'sourceInverseOrigin')
        emit(h,h+24,'cachedSourceInverseOrigin')
    elif owner in (758,212):
        M=struct.unpack_from('<9d',b,frameAt)
        T=struct.unpack_from('<3d',b,frameAt+72)
        earlier=887445 if owner==758 else 180208
        old=struct.unpack_from('<9d',b,earlier)
        oldT=struct.unpack_from('<3d',b,earlier+72)
        assert oldT==T and old[2::3]==M[2::3]
        assert struct.unpack_from('<3d',b,earlier-25)==M[2::3]
        origin=tuple(-sum(x*y for x,y in zip(M[k:k+3],T)) for k in (0,3,6))
        assert struct.unpack_from('<3d',b,earlier-49)==origin
        assert b[frameAt-1]==b[earlier-1]==1
        if owner==758:
            assert old==M and origin==(-.09649999999999999,0.,0.)
        else:
            assert old==( -M[0],-M[1],M[2],-M[3],-M[4],M[5],-M[6],-M[7],M[8])
            assert origin==(0.,-.0015,0.)
            other=old
        emit(frameAt-1,frameAt,'sourceRotationFlag')
        emit(frameAt,frameAt+72,'sourceRotation')
        emit(frameAt+72,frameAt+96,'sourceInverseOrigin')
    else:
        assert owner==356 and c==19000
        assert struct.unpack_from('<6dB',b,frameAt)==(0.,0.,0.,1.,0.,0.,0)
        M=P[2][2]
        T=struct.unpack_from('<3d',b,100844)
        assert T==(0.,0.,-.003175)
        emit(100844,100868,'cachedSourceInverseOrigin')
    band=None
    if owner==356:
        pattern=tag('moLPattern_c')
        p=63563
        assert b[p-len(pattern):p]==pattern and (p,244,'Feature') in G
        integer=tag('moIntegerParameter_c')
        t=65135
        assert b[t-len(integer):t]==integer
        assert b[t+2:t+10]==b'\xff\xfe\xff\x02D\x001\0'
        assert struct.unpack_from('<I',b,t+32)==(10,)
        at,pitch=read_parameter(b,66636,'D3')
        assert at==66668 and pitch==.0635
        cut=next(q for q in broad(b,c) if q[0]==23348)
        assert max(q for q in G if q[0]<cut[0])[1:]==(207,'Sketch')
        assert min(q for q in G if q[0]>cut[1])[1:]==(229,'Extrusion')
        sides={(struct.unpack_from('<I',b,r[1])[0],*halves(b,r[3],3))
               for r in cut[3][0] if set(halves(b,r[3],2))&set(range(25,29))}
        assert sides=={(119,25,28,1),(117,25,27,1),(120,27,26,1),(118,28,26,1)}
        Cp=[struct.unpack_from('<2d',b,r[3]+2) for r in cut[2]]
        top,low=Cp[25][1],Cp[27][1]
        assert abs(top-Cp[28][1])<=TOL and abs(low-Cp[26][1])<=TOL
        assert min(Cp[j][0] for j in (26,28))>profile[0][1][0]>max(Cp[j][0] for j in (25,27))
        assert any(halves(b,q[3],3)==(9,10,0) for q in lines)
        assert abs(XY[9][1]-(XY[3][1]-top))<=TOL
        gaps=[(low-k*pitch,top-k*pitch) for k in range(10)]
        assert all(0<l<h<XY[3][1] for l,h in gaps)
        intervals=[]
        edge=0.
        for l,h in reversed(gaps):
            assert l>edge
            intervals.append((edge,l))
            edge=h
        intervals.append((edge,XY[3][1]))
        band=dict(pitch=pitch,pitchAt=at,count=10,countAt=t+32,
                  seedGap=[low,top],seedPointSlots=[25,27],yLength=XY[3][1],
                  sourceFourthLinePoint=9,intervals=intervals)
        emit(t+32,t+36,'patternInstanceCount')
        emit(at,at+8,'patternPitchMetres')

    n=len(words)
    assert halves(b,flagsAt,1)==(n,)
    end=flagsAt+2+2*n
    emit(listAt,listAt+2,'selectionCount')
    for j,(p,a,d,z,ks) in enumerate(words):
        emit(p,a,'wordArrayDeclaration' if j==0 else 'wordArrayClassReference')
        emit(a,d,'pathKeyCount')
        for k,w in enumerate(ks):
            emit(d+4*k,d+4*k+4,'sourcePathPKey' if w in valid else 'sourcePathKeyUnknown')
    emit(flagsAt,flagsAt+2,'flagArrayCount')
    emit(flagsAt+2,flagsAt+2+n,'firstFlagBytesUnknown')
    emit(flagsAt+2+n,end,'secondFlagBytesUnknown')
    return dict(file=f['sha'],stream=i,save=c,owner=owner,sketch=sketch,offset=listAt,count=n,
                classRef=ref,flagsAt=flagsAt,end=end,distinctKeys=len({row[-1] for row in words}),
                mappedKeys=sorted(valid),unknownKeys=sorted(unknown),profile=profile,M=M,T=T,
                alt=other,band=band)


def main(root,maps,mode,dest):
    files=set()
    found=[]
    cases=[]
    fields=[]
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        if h in files:
            continue
        files.add(h)
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            i,b=s['id'],s['data']
            for m in TYPE.finditer(b):
                a=m.start()-2
                r=core(b,a)
                if r is None:
                    continue
                e,t,w=r
                found.append([h[:8],c,i,a,len(w),True])
                for q in re.finditer(re.escape(struct.pack('<H',t)),b[e:]):
                    a0=q.start()+e-2
                    n=halves(b,a0,1)[0]
                    if n<2 or n>2000:
                        continue
                    v=scan(b,a0,n,t)
                    if v is not None:
                        found.append([h[:8],c,i,a0,n,False])
                case=CASES.get(h[:8])
                if case and case[0]==i and case[4]==a:
                    def put(x,y,k):
                        fields.append([h[:8],i,x,y,'versionedSplitPath.'+k])
                    cases.append(check_profile(f,s,case,r,put))
    if mode=='original':
        assert len(files)==217 and len(found)==7 and len(cases)==5
    else:
        assert mode=='outside' and len(files)==1000 and not found
    if str(dest)=='-':
        print(json.dumps(cases,separators=(',',':')))
    else:
        for c in cases:
            del c['profile'],c['M'],c['T'],c['alt']
            if c['band']:
                for k in ('intervals','seedGap','yLength'):
                    del c['band'][k]
        dest.write_text(json.dumps(dict(files=len(files),tables=sorted(found),cases=cases,fields=sorted(fields)),
                                   separators=(',',':'),sort_keys=True)+'\n')


if __name__=='__main__':
    root,maps,mode,dest=sys.argv[1:]
    main(Path(root),Path(maps),mode,Path(dest))
