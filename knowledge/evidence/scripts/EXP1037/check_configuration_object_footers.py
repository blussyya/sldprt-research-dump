"""Check common object footers at independently known record boundaries."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import sys

B = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B/'EXP183'))
from arrays import inputs, u16

WIDTH = {7000:32, 8000:34, 9000:34, 10000:36, 11000:36, 12000:38, 13000:38,
         14000:38, 15000:38, 16000:38, 17000:38, 18000:38, 19000:40}
EMPTY = b'\xff\xfe\xff\x00'


def read(path,key):
    return {r['file']:r for r in json.loads(lzma.decompress(path.read_bytes()))[key]}


def run(root,maps,owner_path,param_path,helper_path,appearance_path):
    owner = read(owner_path,'rows')
    params = read(param_path,'rows')
    helpers = read(helper_path,'rows')
    appearance = read(appearance_path,'files')
    seen, results, C = set(), [], Counter()
    for f in inputs(root,maps):
        file,code = f['sha'],f['version']
        r = owner.get(file)
        if r is None or file in seen or code not in WIDTH:
            continue
        seen.add(file)
        b = f['streams'][r['stream']]['data']
        v = params.get(file,{})
        checked = {x['at']:x['tableFlag'] for x in v.get('states',())}
        checked.update({x['at']:x['nativeFlag'] for x in v.get('native',())})
        P = defaultdict(list)
        for x in v.get('parameters',()):
            P[x['parent']].append(x)
        A = {q['at']-10:q for q in appearance.get(file,{}).get('rows',())}
        all_markers = sorted([x['at'] for x in r['refs']+r['otherTypedRefs']]
                             +[x['at'] for x in helpers.get(file,{}).get('properties',())])
        out = []
        for j,x in enumerate(r['owners']):
            a,q = x['at'],x['flagAt']
            p = r['owners'][j+1]['at'] if j+1<len(r['owners']) else len(b)
            limit = min(p,next((z for z in all_markers if z>q),len(b)))
            e = q+12
            app = q in A
            if app:
                e = A[q]['end']
            elif b[q+8:q+12]!=bytes(4):
                continue
            if e+2>limit:
                continue
            n = u16(b,e)
            if app:
                C['postAppearanceCounts']+=1
                C['postAppearanceZeroCounts']+=n==0
            if n:
                records = P.get(a,())
                if len(records)!=n or records[0]['countAt']!=e:
                    continue
                start = records[-1]['stop']
            else:
                start = e+2
            width = WIDTH[code]
            stop = start+width
            if stop>limit:
                C['shorter']+=1
                continue
            block = b[start:stop]
            if block[:24]!=bytes(24) or block[24] not in (0,1) or block[25:]!=bytes(width-25):
                C['differentFixedFields']+=1
                continue
            rest = b[stop:limit]
            if rest not in (b'', bytes(2)+EMPTY, bytes(2)+2*EMPTY):
                C['differentTail']+=1
                continue
            strings = (len(rest)-2)//4 if rest else 0
            C['matched']+=1
            C['withAppearance']+=app
            C['oneAt24']+=block[24]==1
            C['emptyCStringSuffix']+=bool(strings)
            if q in checked:
                C['verifiedSuppressionCompared']+=1
                C['verifiedSuppressionMismatch']+=block[24]!=checked[q]
            out.append(dict(at=a,feature=x['feature'],countAt=e,count=n,start=start,stop=stop,end=limit,
                            flagByte=block[24],appearance=app,emptyCStrings=strings))
        if out:
            results.append(dict(file=file,code=code,stream=r['stream'],rows=out))
    print(json.dumps(dict(counts=C,rows=sorted(results,key=lambda r:r['file'])),indent=1))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
