"""Read copied appearance fields and two surrounding display records."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import zlib

BASE = Path(__file__).resolve().parent.parent
if not (BASE/'EXP183').is_dir():
    BASE = Path('research/knowledge/evidence/scripts').resolve()
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183, 236, 317, 327, 340, 606)]
from arrays import inputs
from body_property_prefix import PROP, prefix as body_prefix, style
from component_appearance import WIDE
from display_environment import prefix as equal_prefix
from expanded_face_arrays import BLAST
from repeated_appearances import CLASS, prefix

KINDS = {'DisplayLists__ZLB', 'DisplayLists__Zip'}
FAMILIES = {'Config-N','CMgr','VisualStates'}
BAD = (AssertionError, IndexError, ValueError, struct.error)
SHIFTS = (-4,-2,2,4)
BREAK = b'\xff' * 4


def expand(s, p, reader):
    source = s['data']
    if s['type'] == 'DisplayLists__Zip':
        b = subprocess.run(['node','-e',BLAST,str(reader.resolve()/'src/container/blast.js')],
                           input=source, capture_output=True, check=True).stdout
    else:
        parts = []
        for a,z,x,y in p['chunks']:
            q = zlib.decompress(source[a+8:z])
            assert len(q) == y-x
            parts.append(q)
        b = b''.join(parts)
    assert not p.get('digest') or hashlib.sha256(b).hexdigest() == p['digest']
    return b


def property_copy(b, p):
    try:
        _,_,q,_ = body_prefix(b,p)
        _,_,body,_,_,t = style(b,q)
    except BAD:
        return None
    hits = []
    for m in re.finditer(WIDE,b[:min(p,20000)]):
        r = prefix(b,m.start())
        if r is None:
            continue
        rgb,_,_,a = r
        if a >= p or b[a-32:a] != b[t-32:t] or b[body:body+4] != struct.pack('<I',rgb):
            continue
        n = equal_prefix(b[a:p],b[t:])
        if n >= 100:
            hits.append((n,a,t))
    if not hits:
        return None
    n,a,t = max(hits)
    return (a,t,n) if sum(v[0]==n for v in hits)==1 else None


def short_header(b, p):
    a=p-20
    if a < 0:
        return None
    first,val,third,fourth,last=struct.unpack_from('<5I',b,a)
    if (first,third,fourth,last)!=(0,0,1,0xffffffff) or not 1 <= val <= 65535:
        return None
    return a,val


def eof_block(b, a):
    if len(b)-a not in (32,36,40):
        return None
    first,one,w,w0,w1,next_one = struct.unpack_from('<6I',b,a)
    if one != 1 or next_one != 1 or w0 or w1 or not 1 <= w <= 65535:
        return None
    if any(b[a+24:]):
        return None
    return w


def appearance_rows(b, sources, C):
    for m in re.finditer(CLASS,b):
        pos,x=m.start(),m.end()
        C['appearanceLiterals']+=1
        C['appearanceLiteralShift']+=sum(b.startswith(CLASS,pos+s)for s in SHIFTS)
        try:
            r=prefix(b,x+12)
        except BAD:
            r=None
        if not r:
            yield [pos,x,None,False,[]]
            continue
        _,first,end_strings,y=r
        C['appearancePrefix']+=1
        copied=[]
        for family,other in sources:
            k=other.find(b[pos:y])
            if k>=0:
                copied.append(family)
                C['appearanceSourceShift']+=sum(other[k+s:k+s+y-pos]==b[pos:y]for s in SHIFTS)
        C['appearanceHasFullCopy']+=bool(copied)
        yield [pos,x,[x+12,first,end_strings,y],True,sorted(set(copied))]


def main(root,maps,reader,out):
    code=defaultdict(Counter)
    rows=[]
    for f in inputs(root,maps):
        c=f['version']
        if c>7000:
            continue
        h=f['sha']
        C=code[c]
        sources=[(s['type'],s['data'])for s in f['streams']if s['type']in FAMILIES]
        for s in f['streams']:
            if s['type']not in KINDS:
                continue
            for j,p in enumerate(s['parts']):
                b=expand(s,p,reader)
                arts=list(appearance_rows(b,sources,C))
                C['sections']+=1
                body=None
                if b.count(PROP)==1:
                    o=b.find(PROP)
                    W=short_header(b,o)
                    found=property_copy(b,o)
                    C['oneBodyProperty']+=1
                    C['header']+=W is not None
                    C['checkedAppearanceCopy']+=found is not None
                    if found:
                        x,t,n=found
                        a=t+n
                        v=eof_block(b,a)
                        compared=W is not None and v is not None
                        exact=compared and W[1]==v
                        C['checkedEofShape']+=v is not None
                        C['comparable']+=compared
                        C['sameWord']+=exact
                        if exact:
                            C['shiftedHeaderShape']+=sum(short_header(b,o+w)is not None for w in SHIFTS)
                            C['shiftedEofShape']+=sum(eof_block(b,a+w)is not None for w in SHIFTS if a+w>=0)
                            u=W[0]+4
                            C['shiftedHeaderWordEqual']+=sum(b[u+w:u+w+4]==b[a+8:a+12]for w in SHIFTS)
                            C['shiftedEofWordEqual']+=sum(b[u:u+4]==b[a+8+w:a+12+w]for w in SHIFTS)
                            front=x+n
                            C['frontContinuationMatches']+=b[front:front+len(b)-a]==b[a:]
                            C['secondCopyIsToEof']+=True
                        body=[o,x,t,n,W[0] if W else None,a,len(b),v is not None,exact]
                if arts or body:
                    rows.append([h,s['id'],j,c,s['type'],arts,body])
    total=sum(code.values(),Counter())
    d=dict(total=total,byCode=code,rows=sorted(rows))
    out.write_text(json.dumps(d,separators=(',',':'),sort_keys=True)+'\n')
    print(json.dumps(total,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
