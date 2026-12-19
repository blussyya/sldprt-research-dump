"""Read counted CAM workpiece containers without interpreting segment geometry."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import struct
import sys

S = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(S/f'EXP{n}') for n in (489,377,191)]
from cam_meta import wrapper
from cam_configuration_index import config, declaration, inputs, literal, text
from manager import headers

SHIFTS = (-4,-2,2,4)
STRUCTURE = re.compile(r'(?:Contents/)?Config-(\d+)(?:-Partition)?$')


def marker(name, schema):
    return struct.pack('<3H',0xffff,schema,len(name))+name.encode('ascii')


CHAIN = marker('MWSegmentChain',1)
LINE = marker('MWLine',3)
OFF = marker('MWWorkpieceOffset',1)
BASE = 0x8005
FRAME = struct.pack('<14d',1.,0.,0.,0.,1.,0.,0.,0.,1.,0.,0.,0.,1.,0.)


def u16(b,p):
    return struct.unpack_from('<H',b,p)[0]


def high(v):
    return 0x8000 <= v < 0xffff


def read_packet(b,a,z,count_override=None,inner_override=None):
    def need(test,label):
        if not test:
            raise ValueError(label)

    ranges = []

    def span(p,q,label):
        need(a <= p <= q <= z,label)
        if p<q:
            ranges.append([p,q,label])

    need(b.startswith(FRAME,a),'workpiece frame')
    k=a+112
    span(a,k,'workpieceFrameFieldsUnknown')
    n=u16(b,k) if count_override is None else count_override
    need(0<=n<=64,'chain count')
    span(k,k+2,'segmentChainCount')
    p=k+2
    schema=0
    positions=[]
    read=p
    if n:
        need(b.startswith(CHAIN,p),'chain declaration')
        span(p,p+len(CHAIN),'segmentChainDeclaration')
        p+=len(CHAIN)
        chain,base=struct.unpack_from('<2H',b,p)
        need(high(chain) and base==BASE,'first chain base tags')
        span(p,p+4,'segmentChainTags')
        p+=4
        need(b.startswith(LINE,p),'line declaration')
        span(p,p+len(LINE),'workpieceLineDeclaration')
        p+=len(LINE)
        row=literal(b,p)
        need(row is not None and row[1]=='MWCurve','curve declaration')
        schema=u16(b,p+2)
        need(schema in (6,7),'curve schema')
        span(p,row[0],'workpieceCurveDeclaration')
        read=row[0]
        line_tag=None
        curve_tag=None
        body_width=88+8*(schema-6)
        tail_width=124+8*(schema-6)
        for j in range(n):
            start=read
            if j:
                dup,tag,base,t1,t2=struct.unpack_from('<5H',b,read)
                need(dup==tag==chain and base==BASE and t1==line_tag and t2==curve_tag,
                     'later chain tags')
                span(read,read+10,'segmentChainShortTags')
                read+=10
            base,null,mode,nline=struct.unpack_from('<HIIH',b,read)
            if not j:
                own_mode=mode
            need(base==BASE and null==0 and mode==own_mode and mode in (1,2),'chain prefix')
            span(read,read+10,'segmentChainPrefixFieldsUnknown')
            span(read+10,read+12,'workpieceLineCount')
            read+=12
            if inner_override is not None:
                nline=inner_override
            need(1<=nline<=64,'workpiece line count')
            for _ in range(nline):
                t1,t2,parent,null,mode=struct.unpack_from('<3H2I',b,read)
                if line_tag is None:
                    line_tag,curve_tag=t1,t2
                need(high(t1) and high(t2) and (t1,t2)==(line_tag,curve_tag)
                     and parent==BASE and null==0 and mode==own_mode,'workpiece line tags')
                span(read,read+6,'workpieceLineShortTags')
                span(read+6,read+14,'workpieceLinePrefixFieldsUnknown')
                span(read+14,read+14+body_width,'workpieceLineFieldsUnknown')
                read+=14+body_width
            span(read,read+tail_width,'segmentChainTrailerFieldsUnknown')
            read+=tail_width
            positions.append([start,read,nline,own_mode])
    tail=read
    if b.startswith(OFF,tail):
        read=tail+len(OFF)
        span(tail,read,'workpieceOffsetDeclaration')
        need(high(u16(b,read)) and b[read+2:read+50]==bytes(48)
             and b[read+50:read+66]==struct.pack('<4I',1,1,1,1),'workpiece offset body')
        span(read,read+2,'workpieceOffsetTag')
        span(read+2,read+66,'workpieceOffsetFieldsUnknown')
        read+=66
        form='offset'
    else:
        need(b[read:read+6]==struct.pack('<HI',0,1),'workpiece footer')
        span(read,read+6,'workpieceFooterFieldsUnknown')
        read+=6
        form='ordinary'
    need(read==z,'bounding-box declaration offset')
    return schema,n,positions,form,ranges


def owner(part,b):
    m=declaration(b,'MWConfigurationManager')
    h=next((s for s in part['streams'] if s['type']=='CMgrHdr2'),None)
    if m is None or h is None:
        return None
    v=config(b,m[1])
    if v is None or not v[9]:
        return None
    _,cam_name=text(b,v[1][0])
    labels=[text(b,v[j][0])[1] for j in (5,6,7)]
    try:
        rr,_=headers(h['data'],part['version'])
    except (ValueError,IndexError,struct.error,UnicodeError,AssertionError):
        return None
    data={int(q[1]) for s in part['streams'] if s['type']=='Config-N-Partition'
          and (q:=STRUCTURE.fullmatch(s['name']))}
    same=[r[4] for r in rr if r[6] == cam_name]
    aliases=[r[4] for r in rr if r[7] and r[7] == cam_name]
    active=[r[4] for r in rr if r[3]]
    fits=[r[4] for r in rr if r[6] in labels[1:]]
    return [len(rr),active,same,aliases,sorted(data),fits,
            all(v==cam_name for v in labels),any(v==cam_name for v in labels[1:])]


def main(root,maps,out):
    by=defaultdict(Counter)
    seen=set()
    rows=[]
    rejected=[]
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        if h in seen:
            continue
        seen.add(h)
        for s in f['streams']:
            if s['type']!='GSSLMachineWorks':
                continue
            b,i=s['data'],s['id']
            T=by[c]
            T['camStreams']+=1
            title=declaration(b,'MWWorkpieceFeature')
            bb=[(m.start(),r[0]) for m in re.finditer(rb'MWBoundingBoxGeometry',b)
                if m.start()>=6 and (r:=literal(b,m.start()-6)) and r[1]=='MWBoundingBoxGeometry']
            if not bb or title is None:
                rejected.append([h,i,c,-1,-1,'missing outer declarations'])
                continue
            z=bb[0][0]-6
            meta=wrapper(b,title[1],z)
            if meta is None:
                rejected.append([h,i,c,title[1],z,'workpiece metadata'])
                continue
            a=meta[1]
            join=owner(f,b)
            if join:
                T['comparedConfigurationNames']+=1
                T['singleExactCADConfiguration']+=len(join[2])==1
                T['ambiguousConfigurationNames']+=len(join[2])>1
                T['namesNoCADConfig']+=not join[2]
                T['lastNamePairNoCADConfig']+=not join[5]
                T['uniqueNameMatchesActive']+=len(join[2])==1 and join[2]==join[1]
                T['uniqueNameMatchesInactive']+=len(join[2])==1 and bool(join[1]) and join[2]!=join[1]
                T['uniqueNameWithNativePartition']+=len(join[2])==1 and join[2][0] in join[4]
                T['multiCADConfigurations']+=join[0]>1
            try:
                schema,n,positions,form,ranges=read_packet(b,a,z)
            except (ValueError,AssertionError,struct.error,IndexError) as e:
                rejected.append([h,i,c,a,z,str(e),join])
                continue
            T['boundedPackets']+=1
            T['countedChains']+=n
            T['emptyChainLists']+=not n
            T['curveSchema7WithMode1']+=schema==7 and bool(positions) and positions[0][3]==1
            T['countedLines']+=sum(x[2] for x in positions)
            T['workpieceOffsetContinuations']+=form=='offset'
            T['boundedPacketBytes']+=z-a
            for shift in SHIFTS:
                try:
                    read_packet(b,a+shift,z)
                except (ValueError,AssertionError,struct.error,IndexError):
                    continue
                T['shiftedStartsFit']+=1
            for delta in (-1,1):
                controls=[('wrongChainCountFits',dict(count_override=n+delta))]
                if positions:
                    controls.append(('wrongLineCountFits',dict(inner_override=positions[0][2]+delta)))
                for key,options in controls:
                    try:
                        read_packet(b,a,z,**options)
                    except (ValueError,AssertionError,struct.error,IndexError):
                        continue
                    T[key]+=1
            assert ranges[0][0]==a and ranges[-1][1]==z
            assert all(p==r for (_,p,_),(r,_,__) in zip(ranges,ranges[1:]))
            rows.append([h,i,c,a,z,schema,n,positions,form,join,ranges])
    total=sum(by.values(),Counter())
    for k in ('shiftedStartsFit','wrongChainCountFits','wrongLineCountFits'):
        total.setdefault(k,0)
    out.write_text(json.dumps(dict(totals=total,bySaveCode=by,rows=sorted(rows),
                                   rejected=sorted(rejected)),sort_keys=True,separators=(',',':'))+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
