"""EXP-567. Check reference prefixes without requiring a component wrapper."""
import hashlib
import json
import lzma
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (203, 266, 268)]
from feature_nodes import inputs, xml
from short_reference_prefixes import KEY, body_width, component, short, u16
from topology_naming_rows import indexed_seconds, naming

PAIR = re.compile(re.escape(KEY))
ERROR = (AssertionError, IndexError, KeyError, UnicodeError, ValueError, struct.error)


def prefix(b,p):
    if p<2 or p+38>len(b) or not b.startswith(KEY,p+20):
        return None
    first,second,variant,left,right = struct.unpack_from('<5I',b,p)
    if (first,second) not in ((1,0),(0xffffffff,0xffffffff)) or not 1<=variant<=4096:
        return None
    if not short(u16(b,p-2)) or u16(b,p+36) != 0:
        return None
    return first,second,variant,left,right


def first_name(b,p,ids):
    v = naming(b,p)
    return v if v and v[-2] in ids and 700_000_000<=v[-1]<=2_000_000_000 else None


def fields(p,with_name):
    spans = [[p-2,p,'shortTag'],
             [p,p+4,'firstWordUnknown'],
             [p+4,p+8,'secondWordUnknown'],
             [p+8,p+12,'prefixVariant'],
             [p+12,p+16,'prefixFlagsUnknown'],
             [p+16,p+20,'notNativeIdUnknown'],
             [p+20,p+36,'doubleSentinel'],
             [p+36,p+38,'zeroWordUnknown']]
    if with_name:
        spans += [[p+38,p+40,'namingShortTag'],
                  [p+40,p+42,'namingZeroContext'],
                  [p+42,p+44,'namingFeatureTag'],
                  [p+44,p+46,'namingDocumentWordUnknown'],
                  [p+46,p+50,'namingFeatureId'],
                  [p+50,p+54,'namingSavedSecond']]
    return spans


def main(root,maps,target):
    counts=Counter()
    codes=defaultdict(Counter)
    kinds=defaultdict(Counter)
    rows=[]
    for f in inputs(root,maps):
        sha,code=f['sha'][:8],f['version']
        keys=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        if keys is None:
            counts['filesWithoutKeywords']+=1
            continue
        names={(int(x.get('id')),x.get('Name')) for x in xml(keys) if x.get('id') and x.get('Name')}
        ids={i for i,_ in names}
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b=s['data']
            try:
                seconds=indexed_seconds(b,code,names)
            except ERROR:
                seconds={}
            for m in PAIR.finditer(b):
                p=m.start()-20
                if (record:=prefix(b,p)) is None:
                    continue
                first,_,kind,_,w=record
                g=codes[code]
                t=kinds[kind]
                counts['prefixes']+=1
                g['prefixes']+=1
                t['prefixes']+=1
                nm=first_name(b,p+38,ids)
                comp=component(b,p,body_width(code)) is not None
                counts['withComponent']+=comp
                if nm:
                    counts['namedRows']+=1
                    g['namedRows']+=1
                    t['namedRows']+=1
                    ident,sec=nm[-2:]
                    exact=sec in seconds.get(ident,())
                    counts['exactCreationSecond']+=exact
                    counts['matchingNameWithoutComponent']+=not comp
                    counts['exactCreationSecondWithoutComponent']+=exact and not comp
                    counts['prefixWordEqualsFollowingId']+=w==ident
                    counts['prefixWordIsSomeIndexedId']+=w in ids
                    for shift in (-2,2):
                        counts[f'prefixAt{shift}']+=prefix(b,p+shift) is not None
                        counts[f'nameAt{shift}']+=first_name(b,p+38+shift,ids) is not None
                if not nm and not comp:
                    continue
                counts['checkedRanges']+=1
                counts['signedSentinelHeader']+=first==0xffffffff
                rows.append([sha,s['id'],fields(p,bool(nm))])
    raw=json.dumps(sorted(rows),separators=(',',':')).encode()
    target.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(counts=counts,byCode=codes,byVariant=kinds,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))
if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
