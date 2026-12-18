"""EXP-822. Read the relation lists and check their sketch-local slots."""
from collections import Counter
import json
import math
import lzma
import re
import struct
import sys
from pathlib import Path

B = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(B/f'EXP{i}') for i in (183,192,193,406,416,790)]
from arrays import arrays, inputs, u16, u32
from broader_sketch_arrays import broad
from coincident_relation_helpers import tg
from relations import checks
from verify_template_radii import tag
from virtual import recover

FF = b'\xff'*4
T = 1e-9
S = {'41b71219': (9, ((19451,24897,24911),)), '2fd21507': (9, ((20018,24408,24422),)),
     '72b08e3e': (9, ((22465,25794,26270),(75854,79168,79644),(116346,119660,120136)))}


def row(b, p, arity):
    a = p
    assert b[a+8:a+12] == FF
    ((off,k,d),) = [(o,u32(b,a+o),u16(b,a+o+4)) for o in (26,28,29)
                   if 1<=u32(b,a+o)<=85 and 1<=u16(b,a+o+4)<=32 and u16(b,a+o+10) in (0,65534)]
    head = a+off
    p = head+(16 if off==26 else 14)
    H = []
    for _ in range(arity):
        j = p
        t = u16(b,p)
        name = None
        p += 2
        if t == 0xffff:
            n = u16(b,p+2)
            assert u16(b,p)==1 and 0<n<=64
            raw = b[p+4:p+4+n]
            assert re.fullmatch(rb'sg[A-Za-z0-9_]*Handle[A-Za-z0-9_]*',raw)
            name = raw.decode()
            p += 4+n
        else:
            assert 0x8000<=t<0xffff
        assert b[p+2:p+10] == FF+bytes(4)
        H.append((t,u16(b,p),name,j,p))
        p += 10
    extra = None
    if arity == 2:
        if b[p+8:p+16] == FF*2:
            p += 40
        else:
            start = p
            l,r = struct.unpack_from('<HH',b,p)
            assert k==6 and d==2 and (l,r) in ((1,2),(1,1))
            p,t,name = tg(b,p+4,b'suObArray',False)
            assert u16(b,p)==2
            p += 2
            H0 = []
            for i in range(2):
                s = p
                p,t,nm = tg(b,p,b'sgDimEntityHelpData_c',True)
                if t:
                    v0,v1,flag = struct.unpack_from('<ddH',b,p)
                    assert v0 in (0.,1.) and v1==0. and flag==1
                    H0.append((i,s,p,v0,nm))
                    p += 18
            expected = (1,3) if (l,r)==(1,2) else (2,1)
            assert (len(H0),u16(b,p)) == expected and b[p+2:p+10] == FF*2
            p += 34
            extra = (start,p,[l,r],name,H0)
    elif arity == 3:
        p += 6
    return p,k,d,H,head,extra


def read(b,p,end):
    out = []
    for arity in (1,2,3):
        q = p
        n = u16(b,p)
        p += 2
        assert n<120
        R = []
        for _ in range(n):
            at = p
            hit = row(b,p,arity)
            p = hit[0]
            assert p<=end
            R.append([at,*hit])
        out.append([q,p,R])
    assert p == end
    return out


def third_axis(b,G,H,C):
    xy = [struct.unpack_from('<2d',b,p[3]+2) for p in G[2]]
    x,y,slot = (h[1] for h in H)
    assert max(x,y)<len(xy) and slot<len(G[3])
    assert H[0][0]==H[1][0] and H[0][0] in (0x80c1,0x8183) and H[2][0]==0x80cc
    for offset in (0,-1,1):
        if not 0<=slot+offset<len(G[3]):
            continue
        l = G[3][slot+offset]
        a,z = struct.unpack_from('<HH',b,l[3])
        st,en = xy[a],xy[z]
        dx,dy = en[0]-st[0],en[1]-st[1]
        length = math.hypot(dx,dy)
        if length<=T:
            continue
        A,D = xy[x],xy[y]
        mid = ((A[0]+D[0])/2,(A[1]+D[1])/2)
        ortho = abs((A[0]-D[0])*dx+(A[1]-D[1])*dy)/length
        crossing = abs((mid[0]-st[0])*dy-(mid[1]-st[1])*dx)/length
        key = 'directMirror' if offset==0 else 'shiftedMirror'
        C[key+'Checked'] += 1
        C[key+'Matched'] += max(ortho,crossing)<=T
        if offset==0:
            direct = [x,y,slot,ortho,crossing,bool(u32(b,l[4])&1)]
    return direct


def main(root,maps,dest):
    out, fields = [], []
    all_counts = Counter()
    for f in inputs(root,maps):
        h,c = f['sha'][:8],f['version']
        if h not in S:
            continue
        i, scopes = S[h]
        b = next(s for s in f['streams'] if s['id']==i)['data']
        L = list(arrays(b,c))
        V,_ = recover(b,c,L)
        L += [r[0] for r in V]
        existing = {(x[0],x[1]) for x in L}
        L += [(a,z,P,*G,False) for a,z,P,G in broad(b,c) if (a,z) not in existing]
        for a,e,z in scopes:
            assert b[a:a+32] == bytes(32)
            G = max((x for x in L if x[1]<a),key=lambda x:x[1])
            if c==13000:
                assert z-e==476 and b[e:e+8]==bytes(6)+b'\x04\x00' and u32(b,z)==24
            else:
                assert e+14==z and b[e:e+10]==bytes(10) and 0x8000<=u16(b,e+10)<0xffff
                assert any(b.startswith(tag(name),z) for name in ('moDisplayDistanceDim_c','moDisplayRadialDim_c'))
            Q = read(b,a+32,e)
            for shift in (-2,2):
                try:
                    read(b,a+32+shift,e)
                except (AssertionError,ValueError,struct.error,IndexError):
                    all_counts['shiftedStartMisses'] += 1
                else:
                    raise AssertionError('shifted start closes')
            C, helpers, rr = Counter(),[],[]
            def add(p,z,s):
                if p<z: fields.append([h,i,p,z,'laterSketchRelation.'+s])
            add(a,a+32,'tableLeadUnknown')
            for arity,(lo,hi,rows) in enumerate(Q,1):
                add(lo,lo+2,'listCount')
                for at,p,k,d,H,head,helper in rows:
                    checks(b,G[2],G[3],k,H,C,arity)
                    direct = None
                    if c==13000 and arity==3 and k==11:
                        direct=third_axis(b,G,H,C)
                    add(at,head,'rowPrefixUnknown')
                    add(head,head+4,'relationKind')
                    add(head+4,head+6,'dispatchWord')
                    add(head+6,H[0][3],'rowHeaderUnknown')
                    for t,n,name,j,w in H:
                        add(j,w,'literalHandleTag' if name else 'shortHandleTag')
                        add(w,w+2,'handleSlot')
                        add(w+2,w+10,'handleTailUnknown')
                    tail=H[-1][4]+10
                    if not helper:
                        add(tail,p,'rowTailUnknown')
                    else:
                        helpers.append(helper)
                        assert tail==helper[0]
                        a1,t,n=tg(b,tail+4,b'suObArray',False)
                        add(tail,tail+4,'helperLeadUnknown')
                        add(tail+4,a1,'helperArrayTag')
                        add(a1,a1+2,'helperCount')
                        q=a1+2
                        for j in range(2):
                            begin=q
                            q,t,name=tg(b,q,b'sgDimEntityHelpData_c',True)
                            add(begin,q,'helperObjectTag' if t else 'nullHelperTag')
                            if t:
                                add(q,q+18,'helperBodyUnknown')
                                q+=18
                        add(q,p,'helperTailUnknown')
                    rr.append([at,p,k,d,direct])
            if e+14==z:
                add(e,e+10,'tableTailUnknown')
                add(e+10,e+12,'successorShortTag')
                add(e+12,z,'successorWordUnknown')
            all_counts.update(C)
            all_counts['rows'] += len(rr)
            all_counts['bytes'] += (z if e+14==z else e)-a
            out.append(dict(file=h,save=c,stream=i,range=[a,e,z],array=G[:2],
                            groups=[len(t[2]) for t in Q],helpers=helpers,checks=C,rows=rr))
    assert all_counts['rows']==220 and all_counts['bytes']==19821
    assert all_counts['directMirrorChecked']==60 and all_counts['directMirrorMatched']==51
    assert all_counts['axisChecks']==32 and all_counts['axisMatches']==29
    raw=(json.dumps(dict(cases=out,fields=fields,counts=all_counts),
                    sort_keys=True,separators=(',',':'))+'\n').encode()
    dest.write_bytes(lzma.compress(raw))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
