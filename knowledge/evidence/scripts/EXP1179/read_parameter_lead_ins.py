"""Check repeated parameter-class tags against literal dimension heads."""
from bisect import bisect_left
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import re
import struct
import sys

P = Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,195,458,616)]
from arrays import inputs
from named_scalars import generic
from parameters import CONFIG, NUMBER, candidates, database, features_tag, headers, keyword
from radius_dimension_records import active

E=bytes.fromhex('00000000ffffffff000000000000')
L=re.compile(rb'\xff\xff\x01\x00(..)((?:[A-Z])[A-Za-z0-9_]{2,40}Dim_c)',re.S)
H=struct.Struct('<HIH')
BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)

def main(root, maps, target):
    C=Counter();V=defaultdict(Counter);R=[]
    for f in inputs(root,maps):
        d=f['sha']; c=f['version']
        S={s['type']:s for s in f['streams']}
        K=S.get('KeyWords',S.get('KeyWords__ZLB'))
        if K is None:continue
        try:names,words=keyword(K)
        except BAD:continue
        cfg=active(S.get('CMgrHdr2'),c)
        PMI=S.get('PMISemanticDataDB')
        data=defaultdict(set)
        if PMI is not None:
            try:
                for p in database(PMI,Counter())[0].values():
                    if b'cadText' in p and len(p.get(b'dimItems',[]))==1:
                        x,=p[b'dimItems']
                        if b'value'in x and b'dimSubType'in x:
                            data[p[b'cadText'].decode()].add((x[b'dimSubType'].decode(),x[b'value']))
            except BAD: data.clear()
        for s in f['streams']:
            match=CONFIG.fullmatch(s['name'])
            if match is None:continue
            i,b=s['id'],s['data']; r=V[c]
            try:
                tag=features_tag(b)
                N={a:(z,v,n,t)for a,z,v,n,t in generic(b,tag,c)}
                F=sorted((p,k,n)for p,_,k,n in candidates(b,tag)if(k,n)in names)
            except BAD:continue
            at=[a for a,_,_ in F]
            witnesses = defaultdict(list)
            for m in L.finditer(b):
                lit,p=m.span()
                if len(m[2])!=struct.unpack('<H',m[1])[0] or p+6 not in N:continue
                mode,j=struct.unpack_from('<IH',b,p)
                if mode not in (1,2) or not 0x8000<j<0xffff:continue
                k=m[2].decode()
                if b[lit-14:lit] == E:
                    witnesses[j].append((lit,k,mode))
                r['literal:'+k]+=1
                r['literalHasSamePrefix:'+k]+=b[lit-14:lit]==E
            for a,(z,v,n,t) in N.items():
                r['nodes']+=1
                if a<22 or b[a-22:a-8]!=E:continue
                p,mode,j=H.unpack_from(b,a-8)
                if not (0x8000<p<0xffff and 0x8000<j<0xffff and mode in (1,2)):
                    r['prefixWithoutTags']+=1
                    continue
                r['checked']+=1
                r['nodeDiffersFromParameterTag']+=tag!=j
                r['parameterTagFollowsParentTag']+=j==p+2
                r['field:'+str(mode)]+=1
                r['shiftedPrefix']+=sum(b[a+k-22:a+k-8]==E for k in (-4,-2,2,4))
                earlier=[(w,k,md) for w,k,md in witnesses[j] if w<a]
                ts=sorted({k for w,k,md in earlier})
                r['hasEarlierTagWitness']+=bool(ts)
                r['multipleEarlierSubtypes']+=len(ts)>1
                r['hasEarlierAngleTagWitness']+=any('Ang' in x for x in ts)
                r['hasEarlierRadiusTagWitness']+='ThreeDRadiusDim_c' in ts
                if len(ts)>1:r['multipleLiteralParents']+=1
                type_hints = {'Angle' if k=='AngleDim_c' else 'Length' for k in ts}
                r['mixedLengthAngleWitness'] += len(type_hints)>1
                kind_hint = next(iter(type_hints)) if len(type_hints)==1 else None
                k=bisect_left(at,a)-1
                pmi=[]
                if k>=0 and int(match[1])==cfg:
                    key=n+'@'+F[k][2]
                    pmi=sorted({(kind,jj)for kind,x in data.get(key,()) if x and abs(x)>1e-15
                                for jj in (0,4) if struct.unpack_from('<d',b,v+jj)[0]==x})
                    if pmi:
                        r['exactPMI']+=1
                        for kind in {x for x,jj in pmi}:
                            r['exactPMI:'+kind]+=1
                            if ts:r['exactPMIandSeed:'+kind]+=1
                            if kind_hint and kind in ('Angle','Radial','Diameter','Linear'):
                                expected = 'Angle' if kind=='Angle' else 'Length'
                                r['hintMatchesExactPMIKind'] += kind_hint==expected
                                r['hintRejectsExactPMIKind'] += kind_hint!=expected
                R.append([d[:8],i,c,a,p,mode,j,earlier[:6],pmi,kind_hint])
    for q in V.values(): C.update(q)
    proof = dict(counts=C,versions=V,rows=sorted(R))
    target.write_bytes(lzma.compress(json.dumps(proof,separators=(',',':'),sort_keys=True).encode()))
    print(json.dumps(C,indent=1,sort_keys=True))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
