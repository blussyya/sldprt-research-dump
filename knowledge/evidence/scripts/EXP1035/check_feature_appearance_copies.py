"""Read feature appearance payloads and check their other archive copies."""
from collections import Counter
from hashlib import sha256
import json
import lzma
from pathlib import Path
import struct
import sys

B = Path(__file__).resolve().parents[1]
for n in (183,191,317,327,329):
    sys.path.insert(0,str(B/f'EXP{n}'))
from arrays import inputs, u16
from repeated_appearances import CLASS, appearance, prefix
from config_appearance_tail import parse

FAMILIES = ('CMgr','Config-N','DisplayLists','VisualStates')


def complete(b,q,code,limit):
    lead = prefix(b,q+12)
    if lead is None:
        return
    rgb,first,second,start = lead
    body = appearance(b,start,limit)
    if body is None:
        return
    offsets,_,long_lead = body
    r = parse(b,offsets[-1],code,limit)
    if r is None:
        return
    stop,strings = r
    return rgb,first,second,start,offsets,long_lead,stop,strings


def run(root,maps,owners):
    O = {r['file']:r for r in json.loads(lzma.decompress(owners.read_bytes()))['rows']}
    R, C, seen = [], Counter(), set()
    for f in inputs(root,maps):
        file,code = f['sha'],f['version']
        r = O.get(file)
        if r is None or file in seen:
            continue
        seen.add(file)
        b = f['streams'][r['stream']]['data']
        scopes, counts = [], Counter()
        for j,x in enumerate(r['owners']):
            a = x['flagAt']+10
            if a+12>len(b):
                continue
            original = b.startswith(CLASS,a)
            tag = u16(b,a)
            if not original and not 0x8001<tag<0xffff:
                continue
            q = a+(len(CLASS) if original else 2)
            limit = r['owners'][j+1]['at'] if j+1<len(r['owners']) else len(b)
            result = complete(b,q,code,limit)
            if result is None:
                counts['notAppearance']+=1
                continue
            rgb,first,second,start,fields,lead,end,tail = result
            packed = struct.unpack_from('<I',b,fields[3]+1)[0]
            rgb_same = packed==(rgb&0xffffff)
            copies = {}
            for s in f['streams']:
                kind = s['type']
                if kind not in FAMILIES:
                    continue
                raw = s['data']
                at = raw.find(b[q:end])
                if at<0:
                    continue
                w = complete(raw,at,code,len(raw))
                if w is None or w[-2]!=at+end-q:
                    continue
                copies.setdefault(kind,[]).append([s['id'],at])
            assert 'Config-N' in copies
            counts['instances']+=1
            counts['instancesWithRepeatedRGB']+=rgb_same
            counts['appearanceBytes']+=end-a
            for k in copies:
                counts[k+'Copy']+=1
            for shift in (-2,2):
                alt = parse(b,fields[-1]+shift,code,limit)
                counts['shiftedTail'+str(shift)]+=alt is not None and alt[0]==end
            scopes.append(dict(feature=x['feature'],at=a,payload=q,tag=tag,firstEnd=first,secondEnd=second,
                               prefixEnd=start,bodyFields=fields,extended=lead,tail=tail,end=end,
                               nextObjectAt=limit,rgbMatches=rgb_same,copies=copies,
                               payloadSHA256=sha256(b[q:end]).hexdigest()))
        if not scopes:
            continue
        literals = [x['at'] for x in scopes if x['tag']==0xffff]
        assert len(literals)==1
        tags = {x['tag'] for x in scopes if x['tag']!=0xffff}
        assert len(tags)<=1
        C.update(counts)
        R.append(dict(file=file,code=code,stream=r['stream'],counts=counts,rows=scopes))
    print(json.dumps(dict(counts=C,files=sorted(R,key=lambda r:r['file'])),indent=1))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
