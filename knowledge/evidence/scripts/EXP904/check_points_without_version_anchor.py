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

def read(root,maps,layout,arcs,already):
    old_rows=json.loads(lzma.decompress(Path(already).read_bytes()))["rows"]
    seen={(r["file"],r["stream"],r["archiveRecordId"])for r in old_rows}
    tags=defaultdict(set)
    for r in json.loads(lzma.decompress(Path(layout).read_bytes())):
        tags[r['file'],r['stream']].add(r['pointTag'])
    for r in json.loads(lzma.decompress(Path(arcs).read_bytes())):
        tags[r['file'],r['stream']].add(r['pointTag'])
    out=[];misses=[];C=Counter()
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
                old=geometry(b,entities,0,i)[0];xy=struct.unpack('<2d',old)
                options=[]
                x=n-30
                if x>=p+30 and struct.unpack_from('<H',b,x+24)==(0,):
                    t=struct.unpack_from('<H',b,x-2)[0]
                    if t in tags[sha,s['id']]:
                        options.append((x-2,x,t,False))
                    if b[x-len(DECL):x]==DECL:
                        options.append((x-len(DECL),x,65535,True))
                if len(options)!=1:
                    C['noTypedPoint']+=1;continue
                tagAt,x,t,literal=options[0]
                if (sha,s['id'],tagAt)in seen:
                    C['alreadyChecked']+=1;continue
                vec=struct.unpack_from('<3d',b,x)
                if not all(math.isfinite(y)for y in vec)or vec[2]!=0 or math.dist(vec[:2],xy)>T:
                    C['typedCandidateDifferentGeometry']+=1
                    error=math.dist(vec[:2],xy)
                    misses.append(dict(file=sha,stream=s['id'],archiveRecordId=tagAt,zeroThird=vec[2]==0,
                        receiverErrorMetres=error if math.isfinite(error) else None))
                    continue
                C['withoutVersionAnchor']+=ref is None
                v=ref[2]if ref else None
                C['singlePointRead']+=1
                known=literal or t in tags[sha,s['id']]
                C['pointTagPreviouslySeen']+=known
                zero=b[x+26:x+30]==bytes(4)
                C['wordZero']+=zero
                C['xyBitEqual']+=b[x:x+16]==old
                shifted=struct.unpack_from('<2d',b,x+2)
                C['shiftedStillMatches']+=all(math.isfinite(y)for y in shifted)and math.dist(shifted,xy)<=T
                C['nonzeroReceiver']+=math.hypot(*xy)>T
                src=source(b,name,q,n,code,sketches,0)
                C['namedSourceCompared']+=src is not None
                if src is not None:C['namedSourceMatches']+=math.dist(struct.unpack('<2d',src[0]),xy)<=T
                out.append(dict(file=sha,stream=s['id'],version=code,receiverArray=aa,receiverSketch=owner,
                   pointSlot=i,archiveRecordId=tagAt,coordinateAt=x,tagPreviouslySeen=known,versionToCoordinate=x-v if v is not None else None,
                   fields=[[tagAt,x,'pointClass'],[x,x+24,'receivingPointXYZ'],[x+24,x+26,'nullNext'],[x+26,x+30,'pointWordUnknown']]))
    return dict(counts=C,rows=sorted(out,key=lambda r:(r['file'],r['stream'],r['archiveRecordId'])),
                misses=sorted(misses,key=lambda r:(r['file'],r['stream'],r['archiveRecordId'])))

if __name__=='__main__':print(json.dumps(read(*sys.argv[1:]),indent=2,allow_nan=False))
