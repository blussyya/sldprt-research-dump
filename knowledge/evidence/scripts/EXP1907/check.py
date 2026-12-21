"""Read the checked bounded early configuration row before examining ModelStamps."""
import base64, hashlib, json, lzma, re, struct, sys
from collections import Counter
from pathlib import Path
root=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(root/'EXP191'))
from manager import HDR, ROW, headers, manager, string
u32=lambda b,i:struct.unpack_from('<I',b,i)[0]

def single(raw, cm, scopes):
    assert raw.startswith(HDR) and raw[27:49]==ROW
    assert struct.unpack_from('<H',raw,25)[0]==1
    row=49
    assert u32(raw,row)==1
    ident_at,name=string(raw,row+4)
    ident,stamp=struct.unpack_from('<II',raw,ident_at)
    named,alias=string(raw,ident_at+8)
    tail1,tail2=struct.unpack_from('<II',raw,named)
    tail,_=string(raw,named+8)
    end,_=string(raw,tail)
    assert end==len(raw) and ident==0
    [mgr]=cm
    assert [mgr[3],mgr[4]]==[ident,name]
    names={int(m.group(1)) for s in scopes if (m:=re.fullmatch(r'Config-(\d+)-(?:Partition|FeatureBodies/LocalBodies)',s,re.I))}
    assert names=={ident} and scopes.count('Config-0-Partition')==1
    return dict(row=row,idAt=ident_at,stampAt=ident_at+4,end=end,ident=ident),stamp

p=json.load(lzma.open(root/'EXP1702/proof.json.xz'))
old={r['h']:r for r in p['rows'] if r['g']=='net'}
records=[]; results=Counter()
for q in json.load(sys.stdin):
    before=old[q['h']]
    assert bool(before['active'])==q['priorStrict'] and before['c']==q['code']
    B={}
    for k,(digest,b64) in q.pop('cfg').items():
        raw=base64.b64decode(b64,validate=True)
        assert hashlib.sha256(raw).hexdigest()==digest
        B[k]=raw
    hdr=B['CMgrHdr2']; cm=manager(B['CMgr'])
    f=None
    try:f,stamp=single(hdr,cm,q['scopes'])
    except (AssertionError,ValueError,struct.error,IndexError):pass
    results[q['code'],'input']+=1
    if f is not None:
        results[q['code'],'short row']+=1
        assert q['code']<=3800
        [r],end=headers(hdr,3400)
        assert end==f['end'] and r[0]==f['row'] and r[4]==f['ident'] and r[5]==stamp
        admit=[]
        for shift in (-4,-2,2,4):
            at=f['stampAt']+shift
            admit.append(u32(hdr,at)==stamp)
        assert not any(admit)
        # Reject independent aliases for the active flag, numeric manager and physical source.
        wrong_manager=cm[0].copy();wrong_manager[3]=1
        changed_names=cm[0].copy();changed_names[4]+='!'
        flipped=bytearray(hdr);flipped[f['row']:f['row']+4]=b'\0'*4
        no_final=hdr+b'\0\0\0\0'
        controls=0
        for a,b,c in [(bytes(flipped),cm,q['scopes']),(hdr,[wrong_manager],q['scopes']),
                      (hdr,[changed_names],q['scopes']),(hdr,cm,[*q['scopes'],'Config-1-Partition']),
                      (no_final,cm,q['scopes'])]:
            try:single(a,b,c)
            except (AssertionError,ValueError,struct.error,IndexError):controls+=1
        assert controls==5
        # This equality is measured only after selecting the scope.
        assert len(B['ModelStamps'])==12 and stamp and u32(B['ModelStamps'],4)==stamp
        assert hashlib.sha256(B['ModelStamps']).hexdigest()==before['streamDigest']
        f.update(stampMatchesMiddle=True,wrongStampOffsets=admit,refusedScopeControls=controls)
    else:
        assert q['code']==4100
        [r],end=headers(hdr,4100)
        assert r[3]==1 and r[4]==0 and len(hdr)-r[1]==8
        assert cm[0][3]==r[4] and cm[0][4]==r[6]
    records.append([q['h'],q['code'],q['priorStrict'],len(hdr),q['world'],q['bodies'],q['streamDigest'],q['frameDigest'],f])
assert results=={(3400,'input'):4,(3400,'short row'):4,(3800,'input'):10,(3800,'short row'):10,(4100,'input'):4}
print(json.dumps(dict(rows=records,layoutCounts=[[*k,v] for k,v in sorted(results.items())]),sort_keys=True,separators=(',',':')))
