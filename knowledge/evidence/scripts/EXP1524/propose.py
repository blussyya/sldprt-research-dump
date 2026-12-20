"""Check physical ownership and add only previously outside schema ranges."""
from collections import Counter,defaultdict
import hashlib,json,lzma,sys,zlib
from pathlib import Path
S,ROOT,E=map(Path,sys.argv[1:4])
sys.path.insert(0,str(S.resolve()/'EXP1519'))
from coverage import read,checked,merge,ATLAS_DELTAS

atlas=read(186,'atlas')
proposed=defaultdict(list)
digests={}
w={}
proof=json.loads((E/'original.json').read_text())
assert len(proof['rows'])==11
for row in proof['rows']:
    h,i=row['h'],row['s'];c,_,_,_,table=atlas[h]
    assert row['code']==c and row['config']==0 and row['schema']==1
    assert table[i][0]=='Config0-Schema1' and table[i][1]==row['bytes']
    key=(h[:8],i,None);w[key]=(h,*table[i][:2]);digests[key]=row['digest']
    p,z=row['name']
    a,b,q,end=row['folder']
    x,y=row['preFolderEmpty']
    assert p==43 and y-x==4 and q-b==2
    proposed[key]+=[[0,4,'swiftSchema.saveCodeLE32'],[4,25,'swiftSchema.schemaClass'],
                   [25,43,'swiftSchema.nodeNameClass'],[p,z,'swiftSchema.referencedNodeNameCString'],
                   [x,y,'swiftSchema.earlyEmptyCString'],[a,b,'swiftSchema.detailFolderClass'],
                   [q,end,'swiftSchema.detailFolderCString']]
    for j,k,m,n in row['scope']:
        mg=(h[:8],j,None);assert table[j][0]=='CMgr'
        w[mg]=(h,*table[j][:2]);digests[mg]=row['managerDigest']
        proposed[mg]+=[[k,m,'cmgrSchemaRef.literalClass'],[m,n,'cmgrSchemaRef.checkedSchemaNodeNameCString']]
pending=defaultdict(list)
for k,(h,n,z) in w.items():pending[h].append((k,n,z))
for f in ROOT.rglob('*'):
    if f.suffix.lower()!='.sldprt' or 'not-a-part' in f.parts or '.git' in f.parts:continue
    raw=f.read_bytes();h=hashlib.sha256(raw).hexdigest()
    for k,n,size in pending.pop(h,()):
        d=[]
        for a,z,typ,*rec in atlas[h][3]:
            if not rec or rec[0]!=k[1]:continue
            if typ=='deflate':
                d.append((0,zlib.decompress(raw[a:z],-15)))
            elif typ in ('stream','miniStream'):
                d.append((rec[1],raw[a:z]))
        start=0;sha=hashlib.sha256()
        for offset,b in sorted(d):
            assert start==offset
            sha.update(b);start+=len(b)
        assert start==size and sha.hexdigest()==digests[k]
assert not pending
led={(d,i,None):rr for d,i,rr in read(186,'ledger')if (d,i,None) in w}
for n in ATLAS_DELTAS:
    for d,i,j,rr in checked(n,'delta'):
        k=(d,i,j)
        if k in led:led[k]=merge(led[k],rr,w[k][2])
rows=[];ct=Counter();prior=Counter();blocked=Counter();labels=Counter()
for k,rr in sorted(proposed.items()):
    patch=[]
    for a,z,l in sorted(rr):
        exact=any(x<=a<z<=y and t==l for x,y,t,*_ in led[k])
        if exact:
            prior[w[k][1]]+=z-a
            continue
        outside=any(x<=a<z<=y and t=='outside' for x,y,t,*_ in led[k])
        if not outside:
            # Preserve earlier meanings and incomplete overlaps.
            blocked[w[k][1]]+=z-a
            continue
        patch.append([a,z,l,1524,'outside']);ct[w[k][1]]+=z-a;labels[l]+=z-a
    if patch:
        merge(led[k],patch,w[k][2])
        rows.append([*k,patch])
packed=json.dumps(rows,separators=(',',':')).encode()
(E/'delta.json.xz').write_bytes(lzma.compress(packed))
base=json.loads((S/'EXP1519/counts.json').read_text())
n=sum(ct.values())
base['remainingBytes']['extracted']-=n
base['remainingCMgr']-=ct['CMgr']
base['remainingSwiftSchema']=sum(q for h,(c,_,_,_,ss) in atlas.items()for t,q,_ in ss if t=='Config0-Schema1')-ct['Config0-Schema1']
base.update(affectedStreams=len(rows),byLabel=dict(labels),deltaSHA256=hashlib.sha256(packed).hexdigest(),
        newBytesByFamily=ct,newExtractedBytes=n,proposedExtractedBytes=n,preservedBytes=sum(prior.values()),
        extractedExplicitUnknownChange=0,refinedExtractedBytes=0,preservedByPriorLabel={},refinedByLabel={},labelConflicts=[])
(E/'counts.json').write_text(json.dumps(base,sort_keys=True,indent=2)+'\n')
print(json.dumps(dict(new=ct,prior=prior,blocked=blocked),sort_keys=True))
