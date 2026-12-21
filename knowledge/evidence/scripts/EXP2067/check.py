import base64
from hashlib import sha256
import json
import lzma
from pathlib import Path
import struct
import sys

S=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(S/'EXP191'))
from manager import headers,manager
from struct import unpack_from as U

def decl(name):
    n=name.encode('ascii')
    return struct.pack('<HHH',65535,1,len(n))+n

def digest(b):
    return sha256(b).hexdigest()

def read_proof(e,f):
    return json.load(lzma.open(S/e/f))

def starts(d,pat):
    p=-1
    while (p:=d.find(pat,p+1))>=0:
        yield p

old={r['file']:r for r in read_proof('EXP1020','checked-own.json.xz')['rows']}
scope={}
for x in read_proof('EXP2056','proof.json.xz')['rows']:
    if x['h'].startswith(('916d4a0a','bc3292d7')):
        scope.setdefault(x['h'],[]).append(x)
data={}
D=(-4,-2,2,4)
for l in sys.stdin:
    h,g,c,sel,roles,ds=json.loads(l)
    assert (g,c,sel)==('original',14000,0)
    t={k:base64.b64decode(v,validate=True) for k,v in ds}
    data[h]={**t,'h':h,'roles':roles}

assert set(data)==set(scope)
out=[]
for h,t in sorted(data.items()):
    B,C=t['cnfgobjs'],t['config-0']
    P,V=decl('moPartConfigObject_c'),decl('moVisualProperties_c')
    assert U('<H',B,0)==(1,) and B.startswith(P,2)
    f=2+len(P)
    u,i=U('<II',B,f)
    a=f+10+len(V)
    assert (u,i)==(0,37) and B[f+8:f+10]==bytes(2) and B.startswith(V,f+10)
    O,=old[h]['owners']
    assert O['at']==2 and O['flagAt']==f and O['feature']==i and O['flag']==u and not old[h]['refs']
    [hh],_=headers(t['cmgrhdr2'],14000)
    [cm]=manager(t['cmgr'])
    assert hh[3:5]==[1,0] and (cm[3],cm[4])==(0,hh[6])
    assert t['roles'].get('0') and 'partition' in t['roles']['0']
    T=scope[h]
    for r in T:
        assert r['config']==r['rfCfg']==0 and r['member'] is None and r['activeFeaturesModel']
        assert r['classLiteral'][0][1]=='moMBimport_c' and r['feature'][3]==i and r['modifierMatchesOwner']
        assert digest(t['config-0-resolvedfeatures'])==r['rfDigest']
    # The 192-byte comparison uses the width checked in EXP1498; it does not type this tag.
    q,=starts(C,B[a:a+192])
    v,j,tag=U('<IIH',C,q-10)
    assert (v,j)==(1,i) and 0x8000<tag<0xffff
    owner_shift=[d for d in D if U('<II',C,q-10+d)==(v,j)]
    body_shift=[d for d in D if C[q+d:q+d+192]==B[a:a+192]]
    n=next((j for j,(x,y) in enumerate(zip(C[q:],B[a:])) if x!=y),min(len(C)-q,len(B)-a))
    assert n>=192 and n < min(len(C)-q,len(B)-a)
    wrong,= [x for k,x in data.items() if k!=h]
    others={}
    for key,u2 in [('ownCMgr',t['cmgr']),('ownRF',t['config-0-resolvedfeatures']),('otherConfig',wrong['config-0'])]:
        others[key]={'core':list(starts(u2,B[a:a+192])),'maximal':list(starts(u2,B[a:a+n]))}
    out.append(dict(h=h,cnfgDigest=digest(B),cfgDigest=digest(C),rfDigest=digest(t['config-0-resolvedfeatures']),
                    globalOwnerFlagAt=f,globalOwnerWord=u,ordinaryOwnerFlagAt=q-10,ordinaryOwnerWord=v,
                    feature=i,ordinaryTagAt=q-2,ordinaryTag=tag,copyGlobal=[a,a+n],copyOrdinary=[q,q+n],
                    nativeUnmarked=len(T),
                    ownEmbeddedId=hh[4],controls=dict(ownerShift=owner_shift,copyShift=body_shift,otherMatches=others)))
print(json.dumps(out,separators=(',',':'),sort_keys=True))
