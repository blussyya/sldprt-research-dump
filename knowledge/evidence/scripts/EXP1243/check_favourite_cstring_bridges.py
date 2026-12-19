"""Read the two gaps inside a checked display favourite."""
from bisect import bisect_left
from collections import Counter, defaultdict
import json
import lzma
from math import isfinite
from pathlib import Path
import re
import struct
import sys

BASE = Path(__file__).resolve().parent
DUMP = BASE.parent
sys.path[:0] = [str(DUMP/f'EXP{n}') for n in (183,271,336)]
from arrays import inputs
from display_handle_repeats import strings
from post_favourite_settings import IDENTITY, WIDE_EMPTY

IDENTITIES = re.compile(re.escape(IDENTITY))
STRING_STARTS = re.compile(rb'\xff\xfe\xff')
FAVOURITE = bytes.fromhex('00000000ffffffff')
FIRST = bytes.fromhex('ffffffff0000000000000000')
SHIFTS = (-4,-2,2,4)

def load(p):
    return json.loads(lzma.decompress(p.read_bytes()) if p.suffix=='.xz' else p.read_text())

def anchor(b, x, code):
    tag = x-10
    if tag < 282 or x+330 > len(b):
        return False
    if not (0x8000<=struct.unpack_from('<H',b,tag)[0]<65535 and b[tag+2:x]==FAVOURITE):
        return False
    if b[x+70:x+142]!=IDENTITY or b[x+20:x+28]!=b[x+36:x+44]:
        return False
    if not isfinite(struct.unpack_from('<d',b,x+20)[0]):
        return False
    offsets = (198,202,206,210,306,310,326)+((370,) if code>=11000 else ())
    return all(b[x+j:x+j+4]==WIDE_EMPTY for j in offsets)

def left_strings(b, x, starts):
    matches = []
    for end in (x-292,x-320):
        for j in range(bisect_left(starts,max(0,end-2048)),bisect_left(starts,end-3)):
            q = starts[j]
            v = strings(b,q)
            if v and v[-1]==end:
                matches.append((q,end))
    return len(matches)==1

def related_word_sites(b, x, word):
    # A duplicate near this tail does not identify the word's owner.
    if len(set(word))<3:
        return []
    return [m.start()+max(0,x-192)-x for m in re.finditer(re.escape(word),b[max(0,x-192):x+420])
            if m.start()+max(0,x-192)!=x+334]

def extract(b,x,a,z,code,starts):
    if not anchor(b,x,code) or not left_strings(b,x,starts):
        return None
    if z-a==12 and (a,z)==(x+314,x+326):
        return 'first',b[a:z]==FIRST,False,None,0
    if z-a==40 and (a,z)==(x+330,x+370) and code>=11000:
        word=b[a+4:a+8]
        return 'second',not (any(b[a:a+4]) or any(b[a+8:z])),bool(any(word)),word,related_word_sites(b,x,word)
    return None

def main(root,maps,gap_file,out,mode):
    original = mode=='original'
    selected=defaultdict(list)
    originals={h[:8] for h in load(DUMP/'EXP186'/'atlas.json.xz')} if not original else set()
    if original:
        for h,c,i,kind,a,z,l,r,_ in load(gap_file)['rows']:
            if (kind,l,r)==('Config-N-ResolvedFeatures','parameterDisplayTail.emptyCString','parameterDisplayTail.emptyCString'):
                selected[h[:8],i].append((a,z))
    counts=Counter()
    codes=defaultdict(Counter)
    rows, failures=[], []
    for f in inputs(root,maps):
        h,c=f['sha'][:8],f['version']
        if c<9000 or h in originals:
            continue
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            i,b=s['id'],s['data']
            if original and (h,i) not in selected:
                continue
            starts=[m.start() for m in STRING_STARTS.finditer(b)]
            if original:
                bounds=selected.pop((h,i))
                candidates=[(a-(314 if z-a==12 else 330),a,z) for a,z in bounds]
            else:
                candidates=[]
                for m in IDENTITIES.finditer(b):
                    x=m.start()-70
                    if not anchor(b,x,c) or not left_strings(b,x,starts):
                        continue
                    candidates.append((x,x+314,x+326))
                    if c>=11000:
                        candidates.append((x,x+330,x+370))
            for x,a,z in candidates:
                counts['candidateGaps']+=1
                result=extract(b,x,a,z,c,starts)
                if result is None:
                    counts['missingAnchors']+=1
                    failures.append((h,i,c,a,z,'anchor'))
                    continue
                form,valid,nonzero,word,sites=result
                shift = sum(anchor(b,x+d,c) for d in SHIFTS)
                by_code=codes[c]
                def fits_away(d):
                    payload=b[a+d:z+d]
                    if form=='first':
                        return payload==FIRST
                    return len(payload)==40 and not any(payload[:4]+payload[8:])
                shape_controls=sum(fits_away(d) for d in SHIFTS)
                if not valid:
                    if form=='first':
                        mismatches=[k for k,(u,v) in enumerate(zip(b[a:z],FIRST)) if u!=v]
                    else:
                        mismatches=[k for k,v in enumerate(b[a:z]) if v and not 4<=k<8]
                    failures.append((h,i,c,a,z,'wordShape',mismatches))
                for S in (counts,by_code):
                    S[form+'Tested']+=1
                    S[form+'Exact']+=valid
                    S['shiftedAnchors']+=shift
                    S['shiftedPayloadMatches']+=shape_controls
                    S['secondVariableWordNonzero']+=nonzero
                    S['secondWordWithThreeDistinctBytes']+=form=='second' and len(set(word))>=3
                    S['secondVariableWordNearbyDuplicate']+=bool(sites)
                if valid:
                    rows.append(dict(file=h,stream=i,code=c,a=a,z=z,favoriteBody=x,form=form,
                                     nonzeroVariableWord=nonzero,nearbyWordCopyOffsets=sites if sites else []))
    assert not selected, len(selected)
    result=dict(counts=counts,byCode=codes,rows=sorted(rows,key=lambda r:(r['file'],r['stream'],r['a'])),
                failed=sorted(failures))
    out.write_text(json.dumps(result,sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(counts,sort_keys=True))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:5]),sys.argv[5])
