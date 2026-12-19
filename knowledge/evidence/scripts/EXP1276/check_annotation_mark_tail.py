"""Read the mark packets and terminal manager after the first annotation-view list."""
from collections import Counter, defaultdict
from pathlib import Path
import argparse
import json
import struct
import sys

E = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(E / f'EXP{n}') for n in (183, 191, 203, 237)]
from annotation_views import A, MARK, declare, group, trailer
from arrays import inputs, u16, u32
from feature_nodes import body, xml
from manager import string

EX = declare('moPrtExplViewManager_c')
WIDE = b'\xff\xfe\xff'
MARK_FOOT = struct.pack('<5I', 0, 0, 20, 0, 20) + bytes(16)
ERR = (AssertionError, IndexError, UnicodeError, ValueError, struct.error)
SHIFTS = (-4, -2, 2, 4)
EX_END = {7000: 38, 8000: 38, 9000: 42, 10000: 58,
          **dict.fromkeys(range(11000, 20000, 1000), 66)}


def history_pairs(b):
    # EXP-169 reads the counted saves. Reparse bytes so both extraction maps use the same fields.
    def read_class(p, name):
        t=u16(b,p)
        if t==65535:
            n=u16(b,p+4)
            if b[p+6:p+6+n] != name:
                raise ValueError('History class')
            return p+6+n
        if 0x8000<=t<65535:
            return p+2
        raise ValueError('History tag')
    try:
        p=read_class(0,b'moVersionHistory_c')
        n=u32(b,p)
        if n>1000:
            return set()
        p+=4
        pairs=set()
        for _ in range(n):
            q,_=string(b,p+10)
            version=u32(b,q)
            p=read_class(q+4,b'moDateCodeHistory_c')
            k=u32(b,p)
            if k>100 or p+4+4*k>len(b):
                return set()
            p+=4
            for _ in range(k):
                pairs.add((version,u32(b,p)&0xffffff))
                p+=4
        if p!=len(b) and (len(b)-p!=22 or u32(b,p)):
            return set()
        return pairs
    except ERR:
        return set()


def extent(code):
    return 30 if code < 10000 else 32 if code < 12000 else 48


def node_at(b, a, id_end, stop, code, wire_flags, unnamed=False):
    if a < 0 or id_end + 6 > stop:
        return
    id_value = u32(b, id_end-4)
    if (unnamed and id_value != 0xffffffff) or (not unnamed and not 0 < id_value < 0x80000000):
        return
    if any(u32(b, id_end+d) != value for d,value in wire_flags):
        return
    try:
        n, _ = body(b, id_end, stop, code)
    except ERR:
        return
    if n is None or n[-1]:
        return
    return [a, id_end, *n[:4]]


def manager(b, a, code):
    if a < 0 or not b.startswith(EX, a) or code not in EX_END:
        return
    p = a + len(EX)
    if p+16 >= len(b) or u16(b,p) != 0:
        return
    node = node_at(b, p, p+14, len(b), code, [(-12, 0), (-8, 0x40000000)])
    if not node or len(b)-node[-1] != EX_END[code] or b[-4:] != bytes(4):
        return
    e = node[-1]
    if code >= 11000 and (b[e+20:e+28] != b'\xff'*8 or u32(b,len(b)-12) != 101):
        return
    return [a, p, node, e]


def marker_body(b, d, stop, code, adjustment=0):
    if d < 0 or d+12>stop or (not 0 <= u32(b,d+4) <= 1):
        return
    n = u32(b,d+8) + adjustment
    if not 0 <= n <= 256:
        return
    q = d+12+6*n
    if q+len(MARK_FOOT)>stop:
        return
    if b.startswith(MARK_FOOT, q):
        return n, q, None
    if code < 8000 or u32(b,q) != 1 or u16(b,q+4) != 0:
        return
    node = node_at(b, q, q+18, stop, code, [(-12, 1), (-8, 0x40000000)], unnamed=True)
    if node is None:
        return
    p = node[-1] + (0 if code < 10000 else 4 if code == 10000 else 8)
    if p + len(MARK_FOOT) > stop or not b.startswith(MARK_FOOT, p):
        return
    return n, p, node


def supplemental(b, p, stop, code, base_list, view_tag):
    if p+2>stop:
        return
    if not u16(b,p):
        return ['nullPointer', p, p+2, False, None]
    if p+4>stop:
        return
    tag, n = struct.unpack_from('<2H', b, p)
    if not 0x8000 <= tag < 65535 or n > 1:
        return
    if not n:
        return ['emptyList', p, p+4, tag == base_list, None] if tag == base_list else None
    at = p+4
    if view_tag is None or not b.startswith(struct.pack('<H',view_tag),at):
        return
    # EXP-237 checks the same view body after a literal or short tag.
    fake = b[:at] + A + b[at+2:stop]
    delta = len(A)-2
    try:
        got, end = group(fake,at,code,1,extent(code))
    except ERR:
        return
    r = got[0]
    corrected = [r[0], *(x-delta for x in r[1:6]), r[6], r[7]]
    return ['oneView',p,end-delta,tag == base_list,corrected]


def tail_strings(b, p, stop):
    q = p+4
    out = []
    try:
        for _ in range(2):
            if not b.startswith(WIDE,q):
                return
            z, v = string(b,q)
            if z>stop or v and not v.isprintable():
                return
            out.append([q,z,len(v)])
            q=z
    except ERR:
        return
    return out


def read_primary(b, a, code):
    if a<2 or not b.startswith(A,a):
        return
    n=u16(b,a-2)
    if not 1<=n<=250:
        return
    try:
        rows, p=group(b,a,code,n,extent(code))
        typ,z,_=trailer(b,p,code,max(row[-1] for row in rows),n)
    except ERR:
        return
    return (rows,p,z,typ) if typ else None


def bridge(b, p, z, mark, typ, code):
    # EXP-237 already bounded custom lists. Recover a standard counted extension.
    if typ == 'custom':
        return [p+8,p+12,z,'priorCustom']
    if typ != 'standard':
        return
    q=z+4
    if z+30 == mark:
        return [z,z,z,'withoutExtraList']
    if q+30>mark:
        return
    if code <= 11000 and q+30==mark and u32(b,z)==1:
        return [z,q,q,'legacyExtraWord']
    n=u32(b,z)
    r=q+4*n
    if n<=250 and r+30==mark and all(199<=u32(b,i)<=4096 for i in range(q,r,4)):
        return [z,q,r,'countedViewNumbers']


def same_config_ids(f):
    wanted=defaultdict(set)
    for s in f['streams']:
        if not s['type'] in ('Config-N-ResolvedFeatures','Config-N-FeatureNames'):
            continue
        name=s['name'].split('/')[-1].split('-')
        if len(name)<3 or not name[1].isdigit():
            continue
        from feature_nodes import candidates, features_tag
        try:
            wanted[int(name[1])].update(i for _,_,i,_ in candidates(s['data'],features_tag(s['data'])))
        except ERR:
            continue
    return wanted


def main(fixtures,maps,out):
    totals=Counter()
    by=defaultdict(Counter)
    result=[]
    seen=set()
    for f in inputs(fixtures,maps):
        h,c=f['sha'],f['version']
        if h in seen:
            continue
        seen.add(h)
        kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        ids={int(v.get('id')) for v in xml(kw) if v.get('id') and v.get('Name')} if kw else set()
        hs=next((s for s in f['streams'] if s['type']=='History'),None)
        hp=history_pairs(hs['data']) if hs else set()
        config=None
        for s in f['streams']:
            if s['type']!='Config-N':
                continue
            b=s['data']
            A0=b.find(A)
            if A0<0:
                continue
            C=by[c]
            C['typedViewCandidates']+=1
            found=read_primary(b,A0,c)
            if not found:
                C['primaryLayoutRejected']+=1
                continue
            main,p,z,typ=found
            C['primaryLayoutChecked']+=1
            i=s['id']
            m=b.find(MARK,z)
            e=b.rfind(EX,z)
            manager_row=manager(b,e,c) if e>=0 else None
            stop=e if manager_row else len(b)
            R=dict(file=h,code=c,stream=i,streamEnd=len(b),primary=[A0,p,z,typ],fields=[],checks={})
            F=R['fields']; G=R['checks']
            pool={t[-1] for t in main}
            if manager_row:
                C['terminalManagers']+=1
                q,p0,node,nend=manager_row
                owner=u32(b,p0+10)
                F.append([q,p0,'explodedManagerDeclaration'])
                C['managerNodeMatchesKeywordId']+=owner in ids
                u,v=node[3]+29,node[3]+41
                version_ok=(u32(b,u),u32(b,v)&0xffffff) in hp
                C['managerVersionPairMatchesHistory']+=version_ok
                if version_ok:
                    F.extend([[p0,u,'explodedInlineNodeUnknown'],
                              [u,u+4,'explodedNodeRelease'],
                              [u+4,v,'explodedInlineNodeUnknown'],
                              [v,v+3,'explodedNodeBuildDate24'],[v+3,v+4,'explodedNodeBuildDateHighUnknown'],
                              [v+4,nend,'explodedInlineNodeUnknown']])
                else:
                    F.append([p0,nend,'explodedInlineNodeUnknown'])
                F.append([nend,len(b),'explodedManagerFieldsUnknown'])
                for shift in SHIFTS:
                    C[f'shiftManagerDatePair:{shift:+d}']+=(u32(b,u+shift),u32(b,v+shift)&0xffffff) in hp
                for shift in SHIFTS:
                    C[f'shiftManager:{shift:+d}']+=bool(manager(b,e+shift,c))
                G['manager']=manager_row
            g=bridge(b,p,z,m,typ,c) if 0<=m<stop else None
            if g is not None:
                a,q,end,bform=g
                G['bridge']=g
                C['markBoundary']+=1
                if bform=='countedViewNumbers':
                    F.append([a,q,'extraViewNumberCount'])
                elif bform=='legacyExtraWord':
                    C['legacyAnnotationExtraWord']+=1
                    F.append([a,q,'legacyBeforeMarkWordUnknown'])
                if z<end+30:
                    F.append([max(z,end),end+30,'beforeMarkFieldsUnknown'])
                F.append([m,m+len(MARK),'markDeclaration'])
                if bform in ('countedViewNumbers','priorCustom'):
                    opts=[(j,u32(b,j)) for j in range(q,end,4)]
                    C['extraViewNumbers']+=len(opts)
                else:
                    opts=[]
                d=m+len(MARK)
                pm=marker_body(b,d,stop,c)
                if pm is not None:
                    n,r,n0=pm
                    t=d+12+6*n
                    S=supplemental(b,r+len(MARK_FOOT),stop,c,u16(b,A0-4),
                                   u16(b,main[1][0]) if len(main)>1 else None)
                    C['markCountedPackets']+=1
                    C['markCountedRows']+=n
                    F.extend([[d,d+8,'markPacketHeaderUnknown'],[d+8,d+12,'markEntryCount']])
                    if n:
                        F.append([d+12,t,'markEntriesUnknown'])
                    if n0 is not None:
                        C['markEmbeddedInlineNodes']+=1
                        F.append([t,r,'markEmbeddedInlineNodeUnknown'])
                    F.append([r,r+len(MARK_FOOT),'markFixedFieldsUnknown'])
                    G['mark']=[d,t,r,n0]
                    if config is None:
                        config=same_config_ids(f)
                    cfg_id=int(s['name'].split('/')[-1].split('-')[1])
                    known=config.get(cfg_id,set()) & ids
                    for j in range(d+12,t,6):
                        C['markEntryIdInSameConfig']+=u32(b,j) in known
                        C['markEntryIdInPrimaryViews']+=u32(b,j) in pool
                        C['markEntryShortInPrimaryViews']+=u16(b,j+4) in pool
                    for shift in SHIFTS:
                        C[f'shiftMark:{shift:+d}']+=bool(marker_body(b,d+shift,stop,c))
                    for delta in (-1,1):
                        C[f'markCountControl:{delta:+d}']+=bool(marker_body(b,d,stop,c,delta))
                    if S:
                        form, a, k, same, vr = S
                        G['supplemental']=S[:4]+([vr[0],vr[3],vr[4],vr[5],vr[6]] if vr else [])
                        C['markList.'+form]+=1
                        if form=='nullPointer':
                            F.append([a,k,'markNullObject'])
                        else:
                            F.extend([[a,a+2,'markViewListClass' if same else 'markViewListTagUnknown'],
                                      [a+2,a+4,'markViewListCount']])
                        if vr:
                            va,head,txt,q,end,last,flag,no=vr
                            C['markViewIdInPrimary']+=no in pool
                            F.extend([[va,head,'annotationViewClassCopy'],[head,txt,'annotationViewNameCString'],
                                      [txt,txt+1,'annotationViewRotationFlag']])
                            if flag:
                                F.append([txt+1,q,'annotationViewRotationMatrix'])
                            F.extend([[q,q+85,'annotationViewFieldsUnknown'],
                                      [q+85,q+89,'annotationViewNumber'],
                                      [q+89,last,'annotationViewTailUnknown']])
                        ends=tail_strings(b,k,stop)
                        if ends:
                            F.append([k,k+4,'beforeMarkOptionStringsUnknown'])
                            F.extend([q,r,'markOptionCStringUnknown'] for q,r,_ in ends)
                else:
                    C['markCountedPacketRejected']+=1
                    S=None
                new_id=S[-1][-1] if S and S[-1] else None
                for j,v in opts:
                    supported=v in pool or v==new_id
                    C['extraNumbersMatchPrimary']+=v in pool
                    C['extraNumbersMatchMarkView']+=v==new_id
                    C['extraNumbersUnmatched']+=not supported
                    C['extraNumbersUnmatchedEqual199']+=not supported and v==199
                    C['extraNumbersUnmatchedEqualGroupHeader']+=not supported and v==u32(b,p)
                    C['extraNumbersUnmatchedMaxPlusOne']+=not supported and v==max(pool)+1
                    if bform=='countedViewNumbers':
                        k='extraViewNumber' if supported else 'extraViewNumberUnknown'
                        F.append([j,j+4,k])
            elif 0<=m<stop:
                C['markWithoutCheckedBridge']+=1
            if F:
                F.sort()
                assert all(a<z and (j==0 or F[j-1][1]<=a) for j,(a,z,_) in enumerate(F))
                result.append(R)
    for x in by.values():
        totals.update(x)
    out.write_text(json.dumps(dict(counts=totals,byCode=by,rows=result),sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(dict(counts=totals,byCode=by),sort_keys=True))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('fixtures','maps','out'):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    main(a.fixtures,a.maps,a.out)
