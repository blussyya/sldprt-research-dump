from collections import Counter,defaultdict
import json,re,struct,sys
from pathlib import Path
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{i}') for i in (179,183,199)]
from arrays import inputs
from config import second,walk
from source_refs import body_width

PATTERN=re.compile(rb'\xff\xff\x01\x00[\x10-\x30]\x00moComp(?:Solid|Surface|Wire)Body_c')
BAD=(AssertionError,IndexError,struct.error,UnicodeError)
counts=Counter()
versions=defaultdict(Counter)
R=[]
for f in inputs(*map(Path,sys.argv[1:3])):
    d,c=f['sha'][:8],f['version']
    if c<4700:continue
    SS={s['name']:s for s in f['streams']}
    for s in f['streams']:
        if s['type']!='Config-N-ResolvedFeatures':continue
        b=s['data'];m=list(PATTERN.finditer(b))
        if not m:continue
        key=s['name'].removesuffix('-ResolvedFeatures')
        if key not in SS:
            counts['missingExactConfigurationTable']+=1
            continue
        g=SS[key];gb=g['data'];spans=[]
        try:walk(gb,second(gb,struct.unpack_from('<I',gb,14)[0]),c,spans,d,g['id'])
        except BAD:
            counts['atomTableStops']+=1
            continue
        atom={r[-1]:r[:2] for r in spans if r[2]=='atom'}
        out=[]
        w=body_width(c)
        for r in m:
            start,end=r.span()
            n=b[start+4]
            if end-start-6!=n:continue
            a=end+2;z=a+w
            if z+2>len(b):continue
            kind=b[start+6:end].decode()
            t,marker=struct.unpack_from('<HH',b,end)
            suffix=struct.unpack_from('<H',b,z)[0]
            C=versions[c]
            C['literalBodies']+=1
            if not (0x8000<=t<0xffff and marker==2 and (w<67 or b[a+43:a+59]==bytes([255])*16)):
                C['componentShapeMisses']+=1
                continue
            x,y=struct.unpack_from('<II',b,a+7)
            valid=[x in atom,y in atom]
            C['componentShape']+=1
            C['bothInAtoms']+=all(valid)
            C['atLeastOneInAtoms']+=any(valid)
            C['neitherInAtoms']+=not any(valid)
            C['sameNonzeroIds']+=bool(x==y and x)
            C['shiftedAtomPairControls']+=sum(all(j in atom for j in struct.unpack_from('<II',b,a+7+k)) for k in (-2,2))
            out.append([start,end,a,z,kind,t,suffix,x,y,atom.get(x),atom.get(y)])
        R.append([d,s['id'],c,s['name'],len(atom),out])
print(json.dumps(dict(counts=counts,bySaveCode=versions,rows=R),indent=2,sort_keys=True))
