"""EXP-573. Read fixed scalar fields in long pre-font records."""
import hashlib
import json
import lzma
import math
import struct
import sys
from collections import Counter,defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,550)]
from arrays import inputs,u32
from dimension_style_tails import ENV,REL,fonts

HEAD=(b'\x01'+bytes(16))*2
DECL=bytes.fromhex('ffff01001300')+b'moLengthUserUnits_c'
I=struct.Struct('<I')
D=struct.Struct('<d')
Q=struct.Struct('<Q')
SIGN=1<<63
PAIRS=(158,186,214,242,286,310)
SCALARS=(34,50,62,74,86,98,110,126,138,342,434)
MODE=(42,46,58,70,82,94,106,118,122,134,146,150,154,174,178,182,202,206,210,
      230,234,238,274,278,282,302,306)


def trial(b,p,q):
    if q-p<500 or b[p:p+34]!=HEAD:
        return False
    offsets=tuple(SCALARS)+(tuple(k for a in PAIRS for k in (a,a+8)))
    if any(not (math.isfinite(v:=D.unpack_from(b,p+k)[0]) and 0<abs(v)<=1.) for k in offsets):
        return False
    return all(D.unpack_from(b,p+k)[0]>0>D.unpack_from(b,p+k+8)[0] for k in PAIRS)


def spans(p):
    r = [[0,17,'firstHead'],[17,34,'secondHead']]
    r.extend([x,x+8,'scalarF64Unknown'] for x in SCALARS)
    r.extend([x,x+4,'modeWordUnknown'] for x in MODE)
    for x in PAIRS:
        r.extend([[x,x+8,'positiveF64Unknown'],[x+8,x+16,'negativeF64Unknown']])
    out=[]
    expected=0
    for a,z,k in sorted(r):
        assert a>=expected
        if a>expected:
            out.append([p+expected,p+a,'betweenScalarsUnknown'])
        out.append([p+a,p+z,k])
        expected=z
    return out


def main(root,maps,target):
    counts=Counter()
    units=defaultdict(Counter)
    modes=defaultdict(Counter)
    shapes=Counter()
    pairs=defaultdict(Counter)
    part=defaultdict(Counter)
    rows=[]
    for f in inputs(root,maps):
        sha,code=f['sha'][:8],f['version']
        for s in f['streams']:
            if s['type']!='Config-N':
                continue
            b=s['data']
            a=b.find(REL)
            z=b.find(ENV,a+len(REL))
            if a<0 or z<a:
                continue
            marks=list(fonts(b,a+len(REL),z,68 if code>=17000 else 64))
            t=b.find(DECL,0,a)
            unit=u32(b,t+len(DECL)) if t>=0 else None
            for idx,((_,p),(q,_)) in enumerate(zip(marks,marks[1:])):
                if q-p<500 or b[p:p+34]!=HEAD:
                    continue
                counts['headCandidates']+=1
                if not trial(b,p,q):
                    continue
                counts['checked']+=1
                shapes[q-p]+=1
                part[code][idx]+=1
                v=D.unpack_from(b,p+34)[0]
                if unit is not None:
                    units[unit][v]+=1
                counts['sameScalar50And434']+=b[p+50:p+58]==b[p+434:p+442]
                if v==.00005:
                    counts['rootScalar5eMinus5']+=1
                elif v==.0000508:
                    counts['rootScalar508eMinus7']+=1
                for x in MODE:
                    modes[x][I.unpack_from(b,p+x)[0]]+=1
                for x in PAIRS:
                    value,opposite=Q.unpack_from(b,p+x)[0],Q.unpack_from(b,p+x+8)[0]
                    pairs[x]['checked']+=1
                    pairs[x]['sameMagnitude']+=value^SIGN==opposite
                    pairs[x]['sameMagnitudeShiftMinusTwo']+=value^SIGN==Q.unpack_from(b,p+x+6)[0]
                    pairs[x]['sameMagnitudeShiftPlusTwo']+=value^SIGN==Q.unpack_from(b,p+x+10)[0]
                for shift in (-2,2):
                    counts['headAt'+str(shift)]+=b[p+shift:p+shift+34]==HEAD
                rows.append([sha,s['id'],spans(p)])
    raw=json.dumps(sorted(rows),separators=(',',':')).encode()
    target.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(counts=counts,byCodeAndFontIndex=part,widths=shapes,units=units,
                         pairChecks=pairs,modes=modes,rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True,indent=2))
if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
