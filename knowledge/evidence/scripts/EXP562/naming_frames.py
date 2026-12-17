"""EXP-562. Read adjacent copied-link frames and counted naming trees."""
import hashlib
import json
import lzma
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183,203,266,268)]
from arrays import inputs, u16, u32
from feature_nodes import xml
from short_reference_prefixes import KEY
from topology_naming_rows import naming

SIGNATURE = re.compile(re.escape(KEY))
LINK = struct.Struct('<HHII')
NODE = struct.Struct('<4HII')
PREF = struct.Struct('<HH')


def high(x):
    return 0x8000 < x < 65535


def saved_second(x):
    return 700_000_000 <= x <= 2_000_000_000


def anchor_links(b, ids):
    links = defaultdict(set)
    exact = set()
    for m in SIGNATURE.finditer(b):
        p = m.start()-20
        if p<2 or p+38>len(b) or u16(b,p+36):
            continue
        a,c,k = struct.unpack_from('<3I',b,p)
        if (a,c) not in ((1,0),(0xffffffff,0xffffffff)) or not 1<=k<=4096:
            continue
        z = p+38
        while (r := naming(b,z)) is not None:
            tag,slot,ident,t = r
            if ident in ids and saved_second(t):
                links[tag,slot].add((ident,t))
                exact.add(z+4)
            z += 20
    return {k:v for k,v in links.items() if len({i for i,_ in v})>=2}, exact


def copied_links(b, witnesses, original):
    found = {}
    for pair, expected in witnesses.items():
        marker = re.compile(re.escape(PREF.pack(*pair)))
        for m in marker.finditer(b):
            a = m.start()
            if a in original or a+12>len(b):
                continue
            if LINK.unpack_from(b,a)[2:] in expected:
                found[a] = pair
    return found


def read_tree_node(b,p,pair,roles,depth):
    if depth>7 or p+20>len(b):
        raise ValueError('depth or length')
    tag,context,j,k,ident,t = NODE.unpack_from(b,p)
    if not high(tag) or (depth and context) or (j,k)!=pair or not saved_second(t):
        raise ValueError('node')
    a = p+16
    rows = []
    if a+16<=len(b) and high(u16(b,a)) and u16(b,a+2)==0 and PREF.unpack_from(b,a+4)==pair:
        rows,stop = read_tree_node(b,a,pair,roles,depth+1)
        v,z,kind = u32(b,stop),stop+4,'branch'
    elif a+12<=len(b) and u32(b,a+4)==0xffffffff and u32(b,a+8)==0:
        v,z,kind = u32(b,a),a+12,'longLeaf'
    else:
        v,z,kind = u32(b,a),a+4,'shortLeaf'
    if v>1_000_000 or roles.setdefault(tag,kind)!=kind:
        raise ValueError('width or value')
    rows.append((p,a,z,depth,kind,v,(ident,t)))
    return rows,z


def whole_tree(b,p,pair,witness):
    if p<4 or p+18>len(b):
        return
    n = u32(b,p-4)
    tag,context,*_ = NODE.unpack_from(b,p)
    if not 3<=n<=4096 or not high(tag) or context>0x7fff:
        return
    cursor = p
    records,roles = [],{}
    expect = b[p:p+4]
    try:
        for j in range(1,n+1):
            if not b.startswith(expect,cursor):
                return
            tree,cursor = read_tree_node(b,cursor,pair,roles,0)
            if tree[-1][4]!='branch' or tree[-1][5]!=j:
                return
            records.extend(tree)
        if u16(b,cursor)!=n or not high(u16(b,cursor+2)):
            return
    except (ValueError,struct.error,IndexError):
        return
    checked = sum(r[6] in witness for r in records)
    if checked*5>=len(records)*4:
        return n,cursor,records,checked


def adjacent(b, ordered, counts, by_width):
    for f,z in zip(ordered,ordered[1:]):
        a = f+12
        n = z-a
        if n not in (4,8,12,16,20,24):
            continue
        detail = by_width[n]
        detail['candidates'] += 1
        x = z-4
        tag,context = PREF.unpack_from(b,x)
        if not high(tag) or context>0x7fff:
            continue
        counts['boundedIntervals'] += 1
        detail['shortClassPrefix'] += 1
        detail['zeroContext'] += context==0
        for shift in (-2,2):
            shifted,q = PREF.unpack_from(b,x+shift)
            detail['shortPrefixAtShift'+str(shift)] += high(shifted) and q<=0x7fff
        word = [u32(b,i) for i in range(a,x,4)]
        if word:
            detail['firstWordEqualsPriorFeature'] += word[0]==LINK.unpack_from(b,f)[2]
        pair = len(word)>=3 and word[1:3]==[0xffffffff,0]
        detail['minusOneThenZero'] += pair
        yield a,z,pair


def main():
    root,maps,target = map(Path,sys.argv[1:])
    counts = Counter()
    widths = defaultdict(Counter)
    intervals = []
    trees = []
    for f in inputs(root,maps):
        d,c = f['sha'][:8],f['version']
        pool = {s['type']:s for s in f['streams']}
        key = pool.get('KeyWords') or pool.get('KeyWords__ZLB')
        if key is None:
            continue
        ids = {int(e.get('id')) for e in xml(key) if e.get('id') and e.get('Name')}
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            i,b = s['id'],s['data']
            witness,original = anchor_links(b,ids)
            copies = copied_links(b,witness,original)
            ordered = sorted(copies)
            counts['knownCopiedLinks'] += len(ordered)
            for a,z,pair in adjacent(b,ordered,counts,widths):
                intervals.append([d,i,c,a,z,pair])
            boundary = 0
            for a in ordered:
                p = a-4
                if p<boundary:
                    continue
                pair = copies[a]
                v = whole_tree(b,p,pair,witness[pair])
                if v is None:
                    continue
                n,z,records,checked = v
                counts['completeTrees'] += 1
                counts['topRows'] += n
                counts['treeNodes'] += len(records)
                counts['treeLinksExactWitness'] += checked
                counts['treeLinksInKeywordIndex'] += sum(r[6][0] in ids for r in records)
                boundary = z+2
                spans = [[p-4,p,'treeCount'],[z,z+2,'treeCountRepeat']]
                for start,body,end,depth,kind,val,_ in records:
                    spans.extend([[start,start+2,'treeClassTag'],[start+2,start+4,'treeContextUnknown'],
                                  [start+4,body,'treeLink']])
                    if kind=='branch':
                        spans.append([end-4,end,'treeRowOrdinal' if not depth else 'treeInnerWordUnknown'])
                    elif kind=='shortLeaf':
                        spans.append([body,end,'treeLeafWordUnknown'])
                    else:
                        spans.extend([[body,body+4,'treeLeafWordUnknown'],
                                      [body+4,body+8,'treeLeafMinusOne'],[body+8,end,'treeLeafZero']])
                spans.sort()
                assert all(b==c for (_,b,_),(c,_,_) in zip(spans,spans[1:]))
                trees.append([d,i,c,n,checked,spans])
    raw = json.dumps(dict(intervals=sorted(intervals), trees=sorted(trees)),separators=(',', ':')).encode()
    target.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(counts=counts, byGapWidth=widths,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),sort_keys=True,indent=2))


if __name__=='__main__':
    main()
