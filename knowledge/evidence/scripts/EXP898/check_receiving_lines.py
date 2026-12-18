"""Compare literal and short line backups to checked receiving sketch line slots."""
from pathlib import Path
from collections import Counter,defaultdict
import json,lzma,math,struct,sys
B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B/'EXP219'))
from coordinates import arrays,inputs,geometry,indexed_sketches,object_ranges,recover,candidates,features_tag,source

def select(root,maps,data):
    known=[]
    p=Path(data)
    for r in json.loads(lzma.decompress(p.read_bytes())if p.suffix=='.xz'else p.read_bytes()):
        for q in [*([r['literal']]if 'literal'in r else []), *r.get('possible',[])]:
            known.append(dict(file=r['file'],stream=r['stream'],arc=q['at'],end=q['end'],fields=q['fields']))
    by=defaultdict(list)
    for r in known:by[r['file'],r['stream']].append(r)
    out=[];C=Counter()
    for f in inputs(Path(root),Path(maps)):
        sha,code=f['sha'],f['version']
        for s in f['streams']:
            G=by.pop((sha,s['id']),[])
            if not G:continue
            b=s['data']
            A=list(arrays(b,code))
            ar,failed=recover(b,code,A)
            base=sorted([*A,*(r for r,_,_ in ar)],key=lambda q:q[0])
            refs=list(object_ranges(b,base,code))
            keep={}
            for ar in base:
                for j,row in enumerate(ar[3]):
                    keep[row[1]+43]=(ar[0],ar[2:5],j)
            nodes=list(candidates(b,features_tag(b)))
            _,sketches=indexed_sketches(b,base,nodes)
            for x in G:
                C['records']+=1
                offsets=[a for a,z,l in x['fields']if l=='pointMetres']
                assert len(offsets)==2
                pt=[struct.unpack_from('<3d',b,a)for a in offsets]
                loose=[]
                for g in base:
                    if g[0]>x['arc'] or x['arc']>=g[1]:
                        continue
                    for j in range(len(g[3])):
                        try:q=[struct.unpack('<2d',v)for v in geometry(b,g[2:5],1,j)]
                        except (IndexError,struct.error,AssertionError):
                            C['unsupportedReceiverSlots']+=1;continue
                        if all(math.dist(u[:2],v)<=1e-12 for u,v in zip(pt,q)):
                            loose.append((g[0],j))
                X=[(p,z,i,q,n,name)for p,z,i,q,n,name in refs if p<=x['arc']<z and x['end']<=z]
                row=dict(file=sha,stream=s['id'],arc=x['arc'],version=code,typedBounds=len(X),exactLocalXYCandidates=loose,
                         allZZero=all(v[2]==0 for v in pt))
                C['withExternalBounds']+=bool(X)
                C['withLooseLocalEntity']+=bool(loose)
                if len(X)==1:
                    p,z,i,q,n,name=X[0]
                    if p in keep:
                        array,rs,j=keep[p]
                        try:
                            bits=geometry(b,rs,1,j)
                            receiver=[struct.unpack('<2d',v)for v in bits]
                        except (IndexError,struct.error,AssertionError):
                            C['unsupportedTypedReceiverSlots']+=1;out.append(row);continue
                        error=max(math.dist(a[:2],v) for a,v in zip(pt,receiver))
                        reverse=max(math.dist(a[:2],v) for a,v in zip(pt,receiver[1::-1]+receiver[2:]))
                        pnode=next((ner for ner in reversed(nodes) if ner[1]<=array), None)
                        nearNode=pnode is not None and array-pnode[1]<=600
                        rawXY=[b[a:a+16]for a in offsets]
                        rawXYZ=[b[a:a+24]for a in offsets]
                        C['xyRecordsBitExact']+=rawXY==bits
                        C['xyPairsBitExact']+=sum(a==q for a,q in zip(rawXY,bits))
                        Z=all(t[16:24]==bytes(8)for t in rawXYZ)
                        shifted=[struct.unpack_from('<2d',b,a+2)for a in offsets]
                        finite=all(math.isfinite(x)for p in shifted for x in p)
                        dr=max(math.dist(p,q)for p,q in zip(shifted,receiver))if finite else None
                        C['shiftControlNonfinite']+=not finite
                        C['shiftControlStillMatches']+=dr is not None and dr<=1e-12
                        row.update(receiverSlot=j,receiverSegment=struct.unpack_from('<I',b,rs[1][j][1]+4)[0],
                                   receiverSketch=pnode[2] if nearNode else None,receiverArray=array,bodyScope=p,
                                   receiverErrorMetres=error,reversedErrorMetres=reverse,shifted2BytesErrorMetres=dr,shifted2BytesNonfinite=not finite,
                                   xyBitExact=rawXY==bits,allZBitZero=Z)
                        if error<=1e-12:
                            row['fields']=[[a,a+24,label]for a,label in zip(offsets,('startXYZ','endXYZ'))]
                        else:
                            row['fields']=[]
                        C['typedReceiver']+=1
                        C['typedReceiverExact']+=error<=1e-12
                        C['reverseControlExact']+=reverse<=1e-12
                        # Resolve only names in the already loaded local sketch index.
                        src=source(b,name,q,n,code,sketches,1)
                        if src is not None:
                            z0=[struct.unpack('<2d',v)for v in src]
                            row['sourceErrorMetres']=min(max(math.dist(a[:2],v)for a,v in zip(pt,g))for g in (z0,z0[1::-1]+z0[2:]))
                            C['typedSourceCompared']+=1
                            C['typedSourceExact']+=row['sourceErrorMetres']<=1e-12
                out.append(row)
    assert not by
    return dict(counts=C,rows=sorted(out,key=lambda r:(r['file'],r['stream'],r['arc'])))

if __name__=='__main__':
    print(json.dumps(select(*sys.argv[1:]),indent=2,allow_nan=False))
