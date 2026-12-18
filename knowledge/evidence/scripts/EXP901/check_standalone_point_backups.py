"""Check standalone backup coordinates from the saved reference version anchor."""
from pathlib import Path
from collections import Counter,defaultdict
import json,lzma,math,struct,sys
B=Path('research/knowledge/evidence/scripts')
sys.path.insert(0,str(B/'EXP219'))
from coordinates import arrays,inputs,geometry,indexed_sketches,object_ranges,recover,candidates,features_tag,source,archive

NAME=b'moPointBackedUpData_c'
DECL=b'\xff\xff\x01\0'+struct.pack('<H',len(NAME))+NAME
T=1e-12

def read(root,maps,layout,arcs):
    tags=defaultdict(set)
    for r in json.loads(lzma.decompress(Path(layout).read_bytes())):
        tags[r['file'],r['stream']].add(r['pointTag'])
    for r in json.loads(lzma.decompress(Path(arcs).read_bytes())):
        tags[r['file'],r['stream']].add(r['pointTag'])
    out=[];C=Counter()
    for f in inputs(Path(root),Path(maps)):
        sha,code=f['sha'],f['version']
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':continue
            b=s['data'];A=list(arrays(b,code))
            if not A:continue
            E,_=recover(b,code,A)
            A=sorted([*A,*(r for r,_,_ in E)],key=lambda q:q[0])
            try:F=list(candidates(b,features_tag(b)))
            except (AssertionError,IndexError,ValueError,struct.error):
                F=[];C['unreadableFeatureIndexStreams']+=1
            _,sketches=indexed_sketches(b,A,F)
            owners={}
            for aa in A:
                owner=next((q for q in reversed(F)if q[1]<=aa[0]),None)
                for i,r in enumerate(aa[2]):
                    if r[0]!='p':continue
                    owners[r[1]+45]=(aa[0],aa[2:5],i,owner[2]if owner and aa[0]-owner[1]<=600 else None)
            for p,z,_,q,n,name in object_ranges(b,A,code):
                if p not in owners:continue
                C['receivingPointObjects']+=1
                aa,entities,i,owner=owners[p]
                _,_,_,_,ref=archive(b,p,z)
                if ref is None:
                    C['noVersionAnchor']+=1;continue
                v=ref[2];old=geometry(b,entities,0,i)[0];xy=struct.unpack('<2d',old)
                options=[]
                for tagAt in range(v+12,min(v+46,n-31)):
                    t=struct.unpack_from('<H',b,tagAt)[0]
                    if b.startswith(DECL,tagAt):
                        x=tagAt+len(DECL);literal=True
                    elif 0x8000<=t<0xffff:
                        x=tagAt+2;literal=False
                    else:continue
                    if x+30!=n or struct.unpack_from('<H',b,x+24)!=(0,):continue
                    vec=struct.unpack_from('<3d',b,x)
                    if not all(math.isfinite(y)for y in vec)or vec[2]!=0:continue
                    if math.dist(vec[:2],xy)>T:continue
                    options.append((tagAt,x,t,literal))
                if len(options)!=1:
                    C['noUniquePointRead']+=1;continue
                tagAt,x,t,literal=options[0]
                assert tagAt-v in (18,22)
                assert x-tagAt==(len(DECL)if literal else 2)
                C['singlePointRead']+=1
                known=literal or t in tags[sha,s['id']]
                C['pointTagPreviouslySeen']+=known
                zero=b[x+26:x+30]==bytes(4)
                C['wordZero']+=zero
                C['positiveZeroZ']+=b[x+16:x+24]==bytes(8)
                C['literalPointClass']+=literal
                C['xyBitEqual']+=b[x:x+16]==old
                shifted=struct.unpack_from('<2d',b,x+2)
                shiftedPass=all(math.isfinite(y)for y in shifted)and math.dist(shifted,xy)<=T
                C['shiftedStillMatches']+=shiftedPass
                C['nonzeroShiftedMatches']+=shiftedPass and math.hypot(*xy)>T
                C['nonzeroReceiver']+=math.hypot(*xy)>T
                src=source(b,name,q,n,code,sketches,0)
                C['namedSourceCompared']+=src is not None
                err=math.dist(struct.unpack('<2d',src[0]),xy)if src is not None else None
                if err is not None:C['namedSourceMatches']+=err<=T
                out.append(dict(file=sha,stream=s['id'],version=code,receiverArray=aa,receiverSketch=owner,
                   pointSlot=i,archiveRecordId=tagAt,coordinateAt=x,tagPreviouslySeen=known,literalClass=literal,versionToCoordinate=x-v,
                   sourceErrorMetres=err,zeroReceiver=math.hypot(*xy)<=T,
                   fields=[[tagAt,x,'pointClass'],[x,x+24,'receivingPointXYZ'],[x+24,x+26,'nullNext'],[x+26,x+30,'pointWordUnknown']]))
    return dict(counts=C,rows=sorted(out,key=lambda r:(r['file'],r['stream'],r['archiveRecordId'])))

if __name__=='__main__':print(json.dumps(read(*sys.argv[1:]),indent=2))
