"""Check points and translations in the separately indexed display-prefix frames."""
from collections import Counter, defaultdict
import json
import lzma
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
if not (BASE/'EXP183').is_dir():
    BASE=Path('research/knowledge/evidence/scripts').resolve()
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (1291,1209,1269,183)]
from arrays import inputs
from check_display_basis import pair, values
from check_parameter_display_frames import decode
from check_dimension_attachment_pairs import check, local

NANOMETER=1e-9
SHIFTS=(-4,-2,2,4)
MARK=b'\x01\x00\x01'


def main(root,maps,proof,out):
    anchors=defaultdict(list)
    for h,i,c,a,z,n,F,*_ in json.loads(lzma.decompress(proof.read_bytes()))['rows']:
        assert F==z-113
        anchors[h[:8],i].append((c,a,F,z))
    B=defaultdict(Counter)
    outRows=[]
    for f in inputs(root,maps):
        h=f['sha']
        for s in f['streams']:
            i=s['id'];b=s['data']
            for c,a,F,z in anchors.pop((h[:8],i),()):
                w=F-a
                q=decode(b,F)
                g=B[w]
                g['candidate']+=1
                if not q or q[-1]!=1 or b[F-3:F]!=MARK:
                    g['noMarkerOrScale']+=1
                    continue
                _,_,R,t,_=q
                axes=pair(b,F-51,R+tuple(zip(*R)))
                if axes is None:
                    g['noBasis']+=1
                    continue
                g['axisPair']+=1
                Y,Z,H=axes
                controls=sum(pair(b,F-51+k,R+tuple(zip(*R)))is not None for k in SHIFTS)
                g['basisShift']+=controls
                S=a+4 if w in (158,247)else a
                P=F-125
                if P<S+8:
                    g['noRoomForPoints']+=1
                    continue
                v=abs(struct.unpack_from('<d',b,S)[0])
                if not math.isfinite(v) or v>10:
                    g['badScalar']+=1
                    continue
                r=check(b,P,F,v)
                if r is None:
                    g['badPoints']+=1
                    continue
                test,raw=r
                stable=max(test['plane'],test['origin'])<=NANOMETER
                nonzero=math.hypot(*t)>NANOMETER
                shift_translation=0
                if stable:
                    g['stableNonzeroTranslation']+=nonzero
                    if nonzero:
                        g['zeroTranslationControl']+=math.hypot(*local((0,0,0),R,raw[0]))<=NANOMETER
                        g['negatedTranslationControl']+=math.hypot(*local(tuple(-x for x in t),R,raw[0]))<=NANOMETER
                        g['rowTranslationControl']+=math.hypot(*local(t,R,raw[0],False))<=NANOMETER
                    for k in SHIFTS:
                        v0=struct.unpack_from('<3d',b,F+72+k)
                        shift_translation+=all(math.isfinite(x)for x in v0)and math.hypot(*local(v0,R,raw[0]))<=NANOMETER
                    g['shiftTranslationControl']+=shift_translation
                    if nonzero:
                        g['nonzeroShiftTranslationControl']+=shift_translation
                g['pointPairs']+=1
                g['positiveScalars']+=v>NANOMETER
                g['coplanar']+=test['plane']<=NANOMETER
                g['firstAtOrigin']+=test['origin']<=NANOMETER
                g['coplanarOrigin']+=max(test['plane'],test['origin'])<=NANOMETER
                rs=values(b,P,v,Y,Z)
                assert rs is not None
                positive=v>NANOMETER and test['plane']<=NANOMETER
                direct=positive and rs[0]
                first=positive and rs[1]
                second=positive and rs[2]
                g['direct']+=direct
                g['firstProjection']+=first
                g['secondProjection']+=second
                g['firstProjectionOnly']+=first and not direct and not second
                g['coincidentZeros']+=not positive and v<=NANOMETER and rs[-1]
                swaps=0
                for k in SHIFTS:
                    alt=values(b,P+k,v,Y,Z)
                    qalt=check(b,P+k,F,v) if alt is not None else None
                    swaps+=bool(positive and qalt and qalt[0]['plane']<=NANOMETER and (alt[0] or alt[1]))
                g['pointShift']+=swaps
                outRows.append(dict(file=h,stream=i,code=c,at=P,frame=F,left=S+8,
                    sourcePrefix=a,width=w,mode='prefixFrame',basisMatches=H,marker=True,
                    matchesLength=direct,firstProjection=first,secondProjection=second,
                    coplanar=test['plane']<=NANOMETER,origin=test['origin']<=NANOMETER,
                    translation=nonzero,coincident=bool(v<=NANOMETER and rs[-1]),translationShifts=shift_translation,positiveScalar=v>NANOMETER,basisShifts=controls,pointShifts=swaps))
    assert not anchors
    d=dict(byWidth=B,counts=sum(B.values(),Counter()),rows=sorted(outRows,key=lambda r:(r['file'],r['stream'],r['at'])))
    out.write_text(json.dumps(d,sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(dict(counts=d['counts'],byWidth=B),sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
