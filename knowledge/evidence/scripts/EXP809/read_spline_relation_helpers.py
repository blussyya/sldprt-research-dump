"""EXP-809. Read two master-sketch relation tables and verify the helper endpoints."""
from collections import Counter
import json
import math
import struct
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{i}') for i in (183,192,193,416,790)]
from arrays import arrays,u16,u32
from virtual import recover
from relations import endpoints,inputs
from coincident_relation_helpers import tg
from verify_template_radii import tag

T=1e-9
FF=b'\xff'*4
PART='06b5063b'
SCOPES=((31913,48835,54691,41449,2,1),(68779,88870,93742,78507,6,0))


def read_case(b,a,e,d,i,fields):
    def add(p,z,k):
        assert p<=z
        if p<z:
            fields.append([d,i,p,z,'splineRelation.'+k])
    groups=[]
    helpers=[]
    p=a
    for arity in (1,2,3):
        n=u16(b,p)
        assert n<=100
        add(p,p+2,'listCount')
        p+=2
        rows=[]
        for _ in range(n):
            start=p
            assert b[p+8:p+12]==FF
            [(off,kind,dispatch)]=[(shift,u32(b,p+shift),u16(b,p+shift+4))
              for shift in (26,28,29) if 1<=u32(b,p+shift)<=85 and
              u16(b,p+shift+4) in (2,3) and u16(b,p+shift+10)==65534]
            h=p+off
            mid=h+(16 if off==26 else 14)
            add(p,h,'recordPrefixUnknown')
            add(h,h+4,'relationKind')
            add(h+4,h+6,'dispatch')
            add(h+6,mid,'relationHeaderUnknown')
            p=mid
            handles=[]
            for j in range(arity):
                t=p
                k=u16(b,t)
                assert 0x8000<=k<0xffff
                h=t+2
                assert b[h+2:h+10]==FF+bytes(4)
                handles.append([t,k,u16(b,h)])
                add(t,h,'handleShortTag')
                add(h,h+2,'handleSlot')
                add(h+2,h+6,'handleMinusOne')
                add(h+6,h+10,'handleZeroWord')
                p=h+10
            help=None
            if arity==2:
                if b[p+8:p+16]==FF*2:
                    add(p,p+8,'pairPrefixUnknown')
                    add(p+8,p+16,'pairMinusOneWords')
                    add(p+16,p+40,'pairTailUnknown')
                    p+=40
                else:
                    assert kind==6 and dispatch==2 and b[p:p+4]==bytes.fromhex('02000100')
                    add(p,p+4,'helperLeadUnknown')
                    p+=4
                    o=p
                    p,t,nm=tg(b,p,b'suObArray',False)
                    add(o,p,'helperListTag')
                    assert u16(b,p)==2
                    add(p,p+2,'helperCount')
                    p+=2
                    D=[]
                    for j in range(2):
                        q=p
                        p,t,k=tg(b,p,b'sgDimEntityHelpData_c',True)
                        add(q,p,'helperTag')
                        w=p
                        val=None
                        if t:
                            v,other=struct.unpack_from('<2d',b,p)
                            assert v in (0.,1.) and other==0 and u16(b,p+16)==1
                            val=int(v)
                            add(p,p+8,'endpointSelector')
                            add(p+8,p+16,'secondHelperValueUnknown')
                            add(p+16,p+18,'helperFlagUnknown')
                            p+=18
                        D.append([q,w,p,t,val,k])
                    assert u16(b,p)==3 and b[p+2:p+10]==FF*2
                    add(p,p+2,'helperEndUnknown')
                    add(p+2,p+10,'pairMinusOneWords')
                    add(p+10,p+34,'pairTailUnknown')
                    p+=34
                    help=[o,nm,D]
                    helpers.append([start,p,handles,help])
            elif arity==3:
                add(p,p+6,'tripleTrailerUnknown')
                p+=6
            assert p<=len(b)
            rows.append([start,p,kind,dispatch,handles])
        groups.append(rows)
    assert p==e and b[p:p+10]==bytes(10) and b[p+10:p+12]==bytes.fromhex('5080')
    assert len(helpers)==1
    assert len(groups[2])==0
    return groups,helpers[0]


def geometry(b,items,a,s,h):
    _,_,P,L,A,_=items
    assert not A
    X=[struct.unpack_from('<2d',b,q[3]+2) for q in P]
    n=u16(b,a)
    assert n==6
    assert all(b[a+6+12*j:a+14+12*j]==FF+bytes(4) for j in range(n))
    slots=[u16(b,a+4+12*j) for j in range(n)]
    assert len(set(slots))==6
    E=endpoints(b,L,X,s)
    assert E
    chosen=X[slots[-1 if h else 0]]
    other=X[slots[0 if h else -1]]
    adjacent=X[slots[-2 if h else 1]]
    near=min(math.dist(chosen,p) for p in E)
    wrong=min(math.dist(other,p) for p in E)
    dx,dy=(E[1][k]-E[0][k] for k in range(2))
    sx,sy=(adjacent[k]-chosen[k] for k in range(2))
    cross=abs(dx*sy-dy*sx)/(math.hypot(dx,dy)*math.hypot(sx,sy))
    assert near<=T and wrong>T and cross<=1e-10
    return slots,near,wrong,cross


def main(root,maps,dest):
    f=next(f for f in inputs(root,maps) if f['sha'][:8]==PART)
    s=next(s for s in f['streams'] if s['id']==8)
    b,i=s['data'],s['id']
    assert f['version']==11000 and s['type']=='Config-N-ResolvedFeatures'
    shortA=tag('suObArray')
    shortH=tag('sgDimEntityHelpData_c')
    assert b.count(shortA)==1 and b.count(shortH)==1
    tables=list(arrays(b,11000));more,_=recover(b,11000,tables)
    prior={q[0]:q for q in tables+[r[0] for r in more]}
    fields=[]
    witnesses=[]
    stats=Counter()
    for frame,a,z,cpts,lineSlot,pick in SCOPES:
        groups,H=read_case(b,a,z,PART,i,fields)
        p,q,handles,help=H
        o,name,D=help
        refs=[j for j in range(2) if D[j][-2] is not None]
        r,=refs
        assert handles[r][1:]==[0x8230,0] and handles[1-r][1:]==[0x80c5,lineSlot]
        assert D[r][-2]==pick
        if frame==31913:
            assert b.startswith(tag('cptsSplineList_c'),cpts-len(tag('cptsSplineList_c')))
            assert name=='suObArray' and D[r][-1]=='sgDimEntityHelpData_c'
        else:
            assert name is None and D[r][-1] is None
        P=prior[frame]
        slots,near,wrong,cross=geometry(b,P,cpts,lineSlot,pick)
        A=[struct.unpack_from('<2d',b,q[3]+2) for q in P[2]]
        for r,z0,k,dispatch,(h,) in groups[0]:
            assert k in (4,5) and h[1]==0x80c5
            n=h[2]
            for shift in (-1,0,1):
                if n+shift<0:
                    continue
                E=endpoints(b,P[3],A,n+shift)
                if E is None:
                    if shift==0:stats['axisExcluded']+=1
                    continue
                j=int(k==4)
                kind='direct' if not shift else 'shifted'
                stats[kind+'AxisChecks']+=1
                stats[kind+'AxisFits']+=abs(E[0][j]-E[1][j])<=T
                if not shift:
                    stats['swappedAxisFits']+=abs(E[0][1-j]-E[1][1-j])<=T
        stats['pairs']+=len(groups[1])
        stats['dispatchThree']+=sum(r[3]==3 for r in groups[1])
        stats['boundedBytes']+=z-a
        for shift in (-2,2):
            try:
                read_case(b,a+shift,z,PART,i,[])
            except (AssertionError,IndexError,ValueError,struct.error):
                stats['shiftedStartMisses']+=1
            else:
                raise ValueError('shifted start also completed the relation table')
        witnesses.append([frame,a,z,list(map(len,groups)),p,q,o,cpts,lineSlot,pick,slots,near,wrong,cross])
    assert stats['directAxisFits']==stats['directAxisChecks']==22 and not stats['swappedAxisFits']
    assert stats['shiftedStartMisses']==4 and stats['pairs']==85
    dest.write_text(json.dumps(dict(counts=stats,witnesses=witnesses,fields=sorted(fields)),
                               sort_keys=True,separators=(',',':'))+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
