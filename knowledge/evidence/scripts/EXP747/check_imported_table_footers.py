from collections import Counter, defaultdict
import json
from pathlib import Path
from struct import unpack_from
import sys

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,203)]
from arrays import inputs
from feature_nodes import candidates, features_tag, xml, string

W=defaultdict(list)
for d,i,code,source,a,z,n,*_ in json.loads(Path(sys.argv[3]).read_text())['rows']:
    W[d,i].append([a,z,n])
for d,i,code,n,a,stop,parts,rows in json.loads(Path(sys.argv[4]).read_text()):
    if code==17000:
        W[d,i].append([a,rows[-1][4],n])
M=bytes.fromhex('fffeff0001000000')
F=bytes.fromhex('0000000000000000000000000000000000000000000000000000000000000000040000000000000000000000000001000000010000000000000000000000')
C=Counter()
out=[]
fields=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
    d,c=f['sha'][:8],f['version']
    if not any(k[0]==d for k in W):
        continue
    m=next(s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB'))
    idx={(int(n.get('id')),n.get('Name')) for n in xml(m) if n.get('id') and n.get('Name')}
    for s in f['streams']:
        i,b=s['id'],s['data']
        if (d,i) not in W:
            continue
        nodes=sorted((p,k,n) for p,z,k,n in candidates(b,features_tag(b)) if (k,n) in idx)
        for a,z,n in W.pop((d,i)):
            left=max((p,k,name) for p,k,name in nodes if p<a)
            right=next(((p,k,name) for p,k,name in nodes if p>z), None)
            C['tables']+=1
            if d=='03764871':
                assert len(F)==62 and b[z:z+62]==F
                assert right and right[0]==z+64 and unpack_from('<H',b,z+62)[0]==0x9f90
                assert not any(b[z+x:z+62+x]==F for x in (-2,2))
                out.append([d,i,c,a,z,n,left[:2],right[:2],0,z+62,right[0]])
                fields.append([d,i,z,z+62,'importedFaceTable.footerUnknown'])
                C['fixedFooterReachesIndexedNode']+=1
                continue
            assert b[z:z+18]==bytes(18) and b[z+18:z+26]==M
            stop,stored=string(b,z+26)
            assert stored==left[-1]
            fields.extend([
                [d,i,z,z+18,'importedFaceTable.preAliasZeroBytesUnknown'],
                [d,i,z+18,z+22,'importedFaceTable.emptyCString'],
                [d,i,z+22,z+26,'importedFaceTable.aliasCount'],
                [d,i,z+26,stop,'importedFaceTable.featureNameCopy'],
            ])
            C['matchedFeatureNameCopies']+=1
            if not right:
                assert len(b)==stop+8 and b[stop:]==bytes(8)
                end=len(b)
                C['copiesReachStreamEnd']+=1
            else:
                end=right[0]-2
                assert end==stop+4 and b[stop:end]==bytes(4) and b[end:end+2]!=bytes(2)
                C['copiesReachIndexedNode']+=1
            fields.append([d,i,stop,end,'importedFaceTable.postAliasZeroBytesUnknown'])
            out.append([d,i,c,a,z,n,left[:2],right[:2] if right else None,len(stored),stop,end])
assert not W
print(json.dumps(dict(counts=C,rows=sorted(out),fields=sorted(fields)),indent=2,sort_keys=True))
