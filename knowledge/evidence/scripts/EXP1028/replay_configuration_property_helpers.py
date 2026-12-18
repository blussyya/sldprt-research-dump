"""Replay the first CnfgObjs class indexes and verify property names and IDs."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import re
import struct
import sys
from xml.etree import ElementTree as ET

B = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B/'EXP191'))
from manager import inputs, string, u16, u32

HELPER = b'\xff\xff\x00\x00\x13\x00suOlePropertyHelper'
WIDE = b'\xff\xfe\xff'
PROPERTIES = re.compile(r'Config-(\d+)-Properties\.xml$')


def property_record(b,a,q):
    z,name = string(b,q)
    assert b[q:q+3]==WIDE and name and name.isprintable() and z+16<=len(b)
    pid,word,zero,tail = struct.unpack_from('<IIII',b,z)
    assert pid>0 and (word,zero,tail)==(2,0,0x20000000)
    return dict(at=a,nameAt=q,idAt=z,stop=z+16,pid=pid),name


def property_index(streams):
    R = defaultdict(dict)
    for t in streams:
        m = PROPERTIES.search(t['name'])
        if not m:
            continue
        cfg = int(m[1])
        root = ET.fromstring(t['data'])
        for x in root.iter():
            kind = x.tag.split('}')[-1]
            if kind not in ('property','propertyNameDictionaryElement') or not x.get('name') or not x.get('pid'):
                continue
            R[cfg].setdefault(x.get('name'),defaultdict(set))[kind].add(int(x.get('pid')))
    return R


def replay(b,r,v):
    first = r['refs'][0]['at']
    events = [(o['at'],'part') for o in r['owners'] if o['at']<first]
    events += [(p['at'],'parameter') for p in v['parameters'] if p['at']<first]
    props = []
    for m in re.finditer(re.escape(HELPER),b[:first]):
        p,_ = property_record(b,m.start(),m.end())
        events.append((p['at'],'helper'))
    index, assigned = 1, {}
    pos = 0
    used = []
    while events:
        events.sort(reverse=True)
        a,kind = events.pop()
        assert a>=pos
        pos = a+1
        type_word = u16(b,a)
        if type_word==0xffff:
            assert kind not in assigned
            assigned[kind]=index
            if kind=='helper':
                marker = re.escape(struct.pack('<H',0x8000|index)+WIDE)
                first_after = a+len(HELPER)
                for m in re.finditer(marker,b[first_after:first]):
                    t = first_after+m.start()
                    p,_ = property_record(b,t,t+2)
                    assert p['stop']<=first
                    events.append((t,'helper'))
            index+=1
        else:
            assert type_word==0x8000|assigned[kind]
        used.append(dict(at=a,kind=kind,objectSlot=index,classSlot=assigned[kind]))
        index+=1
    inferred = r['refs'][1]['tag']&0x7fff
    assert inferred==index
    return index,used,assigned.get('helper')


def run(root,maps,owner_path,parameter_path):
    O = {r['file']:r for r in json.loads(lzma.decompress(owner_path.read_bytes()))['rows'] if r['refs']}
    P = {r['file']:r for r in json.loads(lzma.decompress(parameter_path.read_bytes()))['rows']}
    C, rows, seen = Counter(), [], set()
    for f in inputs(root,maps):
        file = f['sha']
        if file in seen or file not in O:
            continue
        seen.add(file)
        r,v = O[file],P[file]
        b = f['streams'][r['stream']]['data']
        next_class, allocations, helper_class = replay(b,r,v)
        helpers = []
        C['classMatches']+=1
        C['allocations']+=len(allocations)
        if helper_class is not None:
            ix = property_index(f['streams'])
            starts = [(m.start(),m.end()) for m in re.finditer(re.escape(HELPER),b)]
            tag = struct.pack('<H',0x8000|helper_class)
            starts += [(m.start(),m.start()+2) for m in re.finditer(re.escape(tag+WIDE),b)]
            for a,q in sorted(starts):
                record,name = property_record(b,a,q)
                z,pid = record['idAt'],record['pid']
                prev = next((g for g in reversed(r['refs']) if g['at']<a),None)
                after = next((g for g in r['refs'] if g['at']>a),None)
                first = next((k['at'] for k in r['owners'] if prev is None or k['at']>prev['at']),None)
                use_prev = prev is not None and (after is None or first is None or a<first)
                own = prev if use_prev else after
                assert own is not None
                ids = ix[own['id']][name]
                assert all(pid in ids[k] for k in ('property','propertyNameDictionaryElement'))
                record.update(config=own['id'],relativeLink='previous' if use_prev else 'following')
                C['propertyMatches']+=1
                C['previousPropertyMatches']+=use_prev
                C['followingPropertyMatches']+=not use_prev
                C['idShiftEarly']+=u32(b,z-2) in ids['property']
                C['idShiftLate']+=u32(b,z+2) in ids['property']
                for side,g in (('AlwaysPrevious',prev),('AlwaysFollowing',after)):
                    if g is not None:
                        C['compare'+side]+=1
                        C['match'+side]+=pid in ix.get(g['id'],{}).get(name,{}).get('property',())
                helpers.append(record)
        rows.append(dict(file=file,code=f['version'],stream=r['stream'],referenceClass=next_class,
                         helperClass=helper_class,allocations=allocations,properties=helpers))
    assert set(O)==seen and C['propertyMatches']==138
    print(json.dumps(dict(counts=C,rows=sorted(rows,key=lambda r:r['file'])),indent=1))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
