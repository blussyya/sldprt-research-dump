"""Add exact typed SWIFT reference spans without selecting a matching face."""
import hashlib,json,lzma,struct,sys,zlib
from pathlib import Path
S,ROOT,E=map(Path,sys.argv[1:4])
sys.path.insert(0,str(S.resolve()/'EXP1525'))
from coverage import read,checked,merge,ATLAS_DELTAS,labelled_unknown
from collections import Counter
base=json.loads((S/'EXP1525/counts.json').read_text())
r=json.loads((E/'proof.json').read_text())[0]['ref']
assert r['h'].startswith('636b653d') and r['cfg']==0 and r['i']==18 and r['serial']==1
h=r['h'];i=r['i'];k=(h[:8],i,None)
a=read(186,'atlas');code,_,_,spans,tab=a[h]
n,size,_=tab[i];assert n=='Config0-Schema1' and size==4467 and code==r['c']
F=None
for path in ROOT.rglob('*'):
    if path.suffix.lower()!='.sldprt' or 'not-a-part' in path.parts:continue
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()==h:
        F=raw;break
assert F
parts=[]
for x,z,l,*ss in spans:
    if not ss or ss[0]!=i:continue
    if l=='deflate':parts.append((0,zlib.decompress(F[x:z],-15)))
    elif l in ('stream','miniStream'):parts.append((ss[1],F[x:z]))
b=bytearray()
for x,data in sorted(parts):
    assert len(b)==x
    b.extend(data)
assert len(b)==size and hashlib.sha256(b).hexdigest()==r['schemaHash']
items=[]
for start,text,label in [(400,b'moSwiftPlane_c','swiftSpecialized.planeClass'),
                         (717,b'moSwiftFPlaneRef_c','swiftSpecialized.planeReferenceClass'),
                         (968,b'moSwiftPlaneGeom_c','swiftSpecialized.planeGeometryClass'),
                         (r['faceStart'],b'moFaceRef_c','swiftSpecialized.faceReferenceClass')]:
    sig=struct.pack('<3H',65535,1,len(text))+text
    assert b[start:start+len(sig)]==sig
    items.append([start,start+len(sig),label,1527,'outside'])
assert r['faceStop']-items[-1][1]==38
items.append([items[-1][1],r['faceStop'],'swiftSpecialized.guardedFaceReferenceBodyUnknown',1527,'outside'])
for off,value,label in [(r['ownerAt'],r['owner'],'swiftSpecialized.nativeNameOwnerLE32'),
                        (r['ownerAt']+4,r['stamp'],'swiftSpecialized.nativeNameSavedSecondLE32'),
                        (r['wordAt'],r['word'],'swiftSpecialized.ambiguousNativeNameWordLE32')]:
    assert struct.unpack_from('<I',b,off)[0]==value
    items.append([off,off+4,label,1527,'outside'])
ledger=next(rr for d,j,rr in read(186,'ledger')if (d,j)==k[:2])
for x in ATLAS_DELTAS:
    for d,j,q,rr in checked(x,'delta'):
        if (d,j,q)==k:ledger=merge(ledger,rr,size)
assert all(any(a<=p<q<=b and l=='outside' for a,b,l,*_ in ledger)for p,q,*_ in items)
merge(ledger,items,size)
labels=Counter()
for l,r,n,*_ in items:labels[n]+=r-l
count=sum(labels.values());unknown=sum(v for k,v in labels.items()if labelled_unknown(k))
assert (count,unknown)==(135,38)
p=json.dumps([[*k,items]],separators=(',',':')).encode()
(E/'delta.json.xz').write_bytes(lzma.compress(p))
base['remainingBytes']['extracted']-=count
base['extractedExplicitUnknown']+=unknown
base['remainingSwiftSchema']-=count
base.update(affectedStreams=1,byLabel=labels,deltaSHA256=hashlib.sha256(p).hexdigest(),
        newBytesByFamily={'Config0-Schema1':count},newExtractedBytes=count,proposedExtractedBytes=count,
        extractedExplicitUnknownChange=unknown,preservedBytes=0,refinedExtractedBytes=0,
        preservedByPriorLabel={},refinedByLabel={},labelConflicts=[])
(E/'counts.json').write_text(json.dumps(base,sort_keys=True,indent=2)+'\n')
