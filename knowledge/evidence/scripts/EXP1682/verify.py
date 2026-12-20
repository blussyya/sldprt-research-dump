"""Verify the ordinary VisualStates stream and its previously typed atom copies."""
from collections import Counter
from hashlib import sha256
import base64
import json
import lzma
from pathlib import Path
import struct
import sys
import zlib

S,root,scope=map(Path,sys.argv[1:])
scope={q['h']:q for q in json.load(open(scope))}
atlas=json.load(lzma.open(S/'EXP186/atlas.json.xz'))
wanted=set(scope)
physical={}
for f in sorted(root.rglob('*')):
    if f.suffix.lower()!='.sldprt' or 'not-a-part' in f.parts:continue
    raw=f.read_bytes();h=sha256(raw).hexdigest()
    if h not in wanted:continue
    wanted.remove(h)
    q=scope[h]
    code,_,_,rows,streams=atlas[h]
    assert code==q['c'] and streams[q['i']][0]=='VisualStates__ZLB'
    chunks=[]
    for a,z,kind,*rest in rows:
        if not rest or rest[0]!=q['i'] or kind not in ('deflate','stream','miniStream'):continue
        by=raw[a:z]
        if kind=='deflate':
            obj=zlib.decompressobj(-15)
            data=obj.decompress(by,q['total']+1)
            assert obj.eof and not obj.unused_data and not obj.unconsumed_tail
            chunks.append((0,data))
        else:
            chunks.append((rest[1],by))
    data=bytearray()
    for p,b in sorted(chunks):
        assert p==len(data)
        data+=b
    assert len(data)==q['total']
    physical[h]=bytes(data)
assert not wanted
source=json.load(open(S/'EXP783/verified-cut-list-owners.json'))
atom_lists={tuple(v[0] for v in r[15]) for r in source['rows'] if r[0]=='300f9732' and r[2] in ('Config-0','Config-1')}
assert len(atom_lists)==1 and len(next(iter(atom_lists)))==7
old=next(iter(atom_lists))
assert sum(r[0]=='300f9732' for r in source['rows'])==2
reference=next(h for h in scope if h.startswith('300f9732'))
assert len([h for h in atlas if h.startswith('300f9732')])==1
ref_scope=[]
for rr in source['rows']:
    sid=rr[1]
    assert rr[0]==reference[:8] and atlas[reference][4][sid][0]=='Config-N-ResolvedFeatures'
    assert rr[4]-rr[3]==4*(len(old)+1)
    ref_scope.append([reference,sid,int(rr[2].split('-')[1]),rr[3],rr[4]])
preamble=struct.pack('<I',0xffffffff)+bytes(14)
footer=struct.pack('<3I',2,1,2)
W=struct.Struct('<I')
wanted=set(scope); out=[]; lists=[]; proposal=[]
def word(b,p):return W.unpack_from(b,p)[0]
for l in sys.stdin:
    r=json.loads(l);h=r['h'];q=scope[h];wanted.remove(h)
    b=base64.b64decode(r['stream']);decoded=base64.b64decode(r['data'])
    assert physical[h]==b
    assert r['i']==q['i'] and r['j']==q['j']
    p,z=r['comp']
    assert word(b,p-8)==q['size'] and word(b,p-4)==z-p
    obj=zlib.decompressobj()
    vv=obj.decompress(b[p:z],q['size']+1)
    assert obj.eof and not obj.unused_data and not obj.unconsumed_tail and vv==decoded
    assert b[z:]==bytes(8) and len(vv)==q['size'] and word(vv,0)==q['c']
    assert sha256(b).hexdigest()==r['streamHash'] and sha256(vv).hexdigest()==r['expandedHash']
    out.append(dict(h=h,i=q['i'],j=q['j'],c=q['c'],streamHash=r['streamHash'],expandedHash=r['expandedHash'],
                    compressed=r['comp'],compressedHash=sha256(b[p:z]).hexdigest(),end=r['end'],expanded=q['size'],
                    gaps=[[a,e,v,w,sha256(vv[a:e]).hexdigest()] for a,e,v,w in q['gaps']]))
    if not h.startswith('300f9732'):
        assert not any(vv[a+4:a+22]==preamble for a,e,*_ in q['gaps'] if e>=a+22)
        continue
    for a,e,L,R in q['gaps']:
        if (a,e) not in ((3114,3313),(3501,3579)):continue
        p=a+22
        assert vv[a+4:p]==preamble
        n=word(vv,p)
        assert n in (10,3)
        end=p+4*(1+n)
        assert end+24<e and vv[end+12:end+24]==footer
        assert vv[end+12:end+24]==footer
        body=struct.unpack_from('<'+'I'*n,vv,p+4)
        witness=old if n==10 else old[-3:]
        left=end-4*len(witness)
        assert body[-len(witness):]==witness
        copy_shift=[tuple(word(vv,left+4*j+d) for j in range(len(witness)))==witness
                    for d in (-4,-2,2,4)]
        count_shift=[vv[end+12+4*d:end+24+4*d]==footer for d in (-2,-1,1,2)]
        assert not any(copy_shift+count_shift)
        assert a<=p<p+4<=left<end<=e
        proposal.append([h,q['i'],q['j'],p,p+4,'visualBodyList.atomCountLE32'])
        proposal.append([h,q['i'],q['j'],left,end,'visualBodyList.checkedCutListAtomCopiesLE32'])
        lists.append(dict(countAt=p,count=n,verifiedAt=left,verifiedWords=len(witness),end=end,
                          sourceScopeCount=2,allOtherWordsUnassigned=n-len(witness),copyShift=copy_shift,
                          countShift=count_shift,commonFooterAt=end+12))
assert not wanted and len(lists)==2
print(json.dumps(dict(streams=sorted(out,key=lambda r:r['h']),verified=lists,source=ref_scope,proposed=sorted(proposal)),
                 sort_keys=True,separators=(',',':')))
