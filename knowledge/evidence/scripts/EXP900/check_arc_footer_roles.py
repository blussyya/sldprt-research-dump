"""Check ordinary arc CString candidates without recording label contents."""
from pathlib import Path
from collections import Counter,defaultdict
import json
import lzma
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{i}')for i in (170,188,191)]
from names import inputs
from manager import string
from references import tag

def standard_header(b,a):
    try:
        for _ in range(4):
            a,v=tag(b,a,len(b))
            if v[2] not in ('class','wideClass','declaration'):
                return False
        return struct.unpack_from('<H',b,a)==(2,)
    except (AssertionError,IndexError,ValueError,UnicodeError,struct.error):
        return False

def check(root,maps,literals,shorts):
    pending=defaultdict(list)
    for r in json.load(open(literals)):
        pending[r['file'],r['stream']].append((r['arc'],r['fields']))
    for r in json.loads(lzma.decompress(Path(shorts).read_bytes())):
        for q in r['rows']:
            pending[r['file'],r['stream']].append((q['at'],q['fields']))
    counts=Counter()
    rows=[]
    for f in inputs(Path(root),Path(maps)):
        for s in f['streams']:
            b=s['data']
            for start,fields in pending.pop((f['sha'],s['id']),[]):
                a,z=next((a,z)for a,z,k in fields if k=='arcTailUnknown')
                l,end=next((a,z)for a,z,k in fields if k=='arcLabel')
                assert l==z and z-a==7
                actual,text=string(b,l)
                assert actual==end
                counts['records']+=1
                words=[struct.unpack_from('<I',b,u)[0]for u,v,k in fields if k=='pointWordUnknown']
                counts['firstZeroSecond256CentreZero']+=words==[0,256,0]
                probed_zero=not any(b[a:z])
                normal=all(ord(c)>=32 and ord(c)!=127 for c in text)
                if probed_zero and normal and text:
                    counts['zeroPrefixAndPrintable']+=1
                    continue
                counts['nonstandardFooter']+=1
                counts['controlBytesInCandidate']+=not normal
                counts['emptyCandidate']+=not text
                h=all(u>=0x8000 for u in struct.unpack_from('<3H',b,a+1))
                counts['threeHighWords']+=h
                if h:
                    counts['ordinaryExternalHeaderAfterOneByte']+=standard_header(b,a+1)
                rows.append(dict(file=f['sha'],stream=s['id'],record=start,priorCandidateSpan=[l,end]))
    assert not pending
    return dict(counts=counts,rows=sorted(rows,key=lambda r:(r['file'],r['stream'],r['record'])))

if __name__=='__main__':
    print(json.dumps(check(*sys.argv[1:]),sort_keys=True,indent=2))
