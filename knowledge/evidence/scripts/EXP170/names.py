"""EXP-170. Match name records to the document index after reading both archives."""
import gzip
import hashlib
import json
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zlib
from collections import Counter, defaultdict
from pathlib import Path


ENV = b'\xff\xff\x01\x00\x0d\x00moEnvFolder_c'
CONFIG = re.compile(r'^config-(\d+)(-resolvedfeatures)?$')
offsets = (-4, -1, 0, 1, 4)
summary = Counter({"tagShift-1": 0, "tagShift1": 0})
xml_counts = defaultdict(Counter)
old_forms = []
negative_ids = []
tags = Counter()
tails = Counter()
exceptions = []
rows = []


def inputs(root,maps):
    for folder in ['new', 'online', 'original']:
        base = root / ('test files ' + folder)
        for f in sorted(base.rglob('*')):
            if f.suffix.lower() != '.sldprt' or 'not-a-part' in f.parts:
                continue
            b = f.read_bytes()
            digest = hashlib.sha256(b).hexdigest()
            index = json.loads(gzip.decompress((maps / (digest + '.json.gz')).read_bytes()))
            assert digest == index['sha'] and index['size'] == len(b)
            streams = defaultdict(list)
            for a,z,kind,*args in index['spans']:
                if kind == 'deflate':
                    streams[args[0]].append((0,zlib.decompress(b[a:z],-15)))
                elif kind in ('stream','miniStream'):
                    streams[args[0]].append((args[1],b[a:z]))
            for s in index['streams']:
                raw = b''.join(item[1] for item in sorted(streams[s['id']]))
                assert len(raw) == s['n']
                s['data'] = raw
            yield index


def xml(record,digest):
    b = record['data']
    kind = record['type']
    expanded = kind.endswith('__ZLB')
    if expanded:
        b = b''.join(zlib.decompress(b[a+8:z]) for p in record['parts']
                     for a,z,_,_ in p['chunks'])
        assert len(record['parts']) == 1 and record['parts'][0]['kind']=='opaque'
    else:
        assert record['totals']=={'outside':len(b)}
    at = 0 if b.startswith(b'<') else 1
    assert at == 0 or kind.startswith('KeyWords') and b[0] in (133,134)
    assert b'<!DOCTYPE' not in b
    root = ET.fromstring(b[at:])
    counts = xml_counts[kind]
    counts['streams'] += 1
    counts['bytes'] += len(b)
    counts['prefixBytes'] += at
    summary['expandedXML' if expanded else 'streamXML'] += len(b)
    if not kind.startswith('KeyWords'):
        return
    tails[b[:at].hex() or 'absent'] += 1
    assert root.tag == 'Keywords'
    names = set()
    for x in root.iter():
        if x.tag in ('Keywords','Configuration') or not x.get('Name') or not x.get('id'):
            continue
        number = int(x.get('id'))
        if number < 0:
            negative_ids.append(digest)
            summary['negativeId'] += 1
            continue
        assert (number,x.get('Name')) not in names
        names.add((number,x.get('Name')))
    return names


def pair_tag(b):
    # EXP-079: an MFC class reference has the top bit set.
    assert b.count(ENV) == 1
    a = b.index(ENV)+len(ENV)
    word, = struct.unpack_from('<H',b,a)
    assert 0x8000 < word < 0xffff
    return word


def features_tag(b):
    a = 2 if b[2:4] == b'\xff\xff' else 6
    tag,version,n = struct.unpack_from('<HHH',b,a)
    assert (tag,version) == (65535,1)
    k = a+6+n
    assert b[a+6:k] in (b'moFavoriteFolder_c',b'moCommentsFolder_c')
    return struct.unpack_from('<H',b,k)[0]


def candidates(b,tag):
    key = struct.pack('<H',tag)+b'\xff\xfe\xff'
    for hit in re.finditer(re.escape(key),b):
        a = hit.start()
        p = a+5
        if p >= len(b):
            continue
        n = b[p]
        p += 1
        if n == 255:
            n, = struct.unpack_from('<H',b,p)
            p += 2
            if n == 65535:
                n, = struct.unpack_from('<I',b,p)
                p += 4
        z = p+2*n
        if not n or z+12>len(b):
            continue
        try:
            name = b[p:z].decode('utf-16le')
        except UnicodeDecodeError:
            continue
        # EXP-079: two little-endian u32 words precede the feature ID.
        ident, = struct.unpack_from('<I',b,z+8)
        if ident != 0xffffffff:
            yield a,z+12,ident,name


def count(f):
    summary['parts'] += 1
    digest = f['sha'][:8]
    configs = defaultdict(dict)
    doc = None
    for s in f['streams']:
        if s['type'] in ('KeyWords','KeyWords__ZLB','Features','Features__ZLB','.rels') or s['type'].endswith('.xml'):
            tree = xml(s,digest)
            if tree is not None:
                assert doc is None
                if not tree:
                    old_forms.append(digest)
                else:
                    doc=tree
        m = CONFIG.match(s['name'].split('/')[-1].lower())
        if m:
            key = 'rf' if m[2] else 'cfg'
            assert key not in configs[m[1]]
            configs[m[1]][key] = s
    hits = {'cfg':set(),'rf':set()}
    if doc is not None:
        summary['indexedFiles'] += 1
        summary['indexPairs'] += len(doc)
    for number,pair in configs.items():
        tag = pair_tag(pair['cfg']['data'])
        tags[tag] += 1
        if 'rf' in pair:
            assert tag == features_tag(pair['rf']['data'])
            summary['checkedPairs'] += 1
        else:
            summary['configOnly'] += 1
        for where,s in pair.items():
            raw = s['data']
            if where=='rf':
                summary['at2' if raw[2:4]==b'\xff\xff' else 'at6']+=1
            matched = []
            if doc is None:
                continue
            for a,z,index,name in candidates(raw,tag):
                summary[where+'Candidates'] += 1
                for d in offsets:
                    if z+d<=len(raw):
                        value, = struct.unpack_from('<I',raw,z-4+d)
                        summary['shift'+str(d)] += int((value,name) in doc)
                if (index,name) not in doc:
                    exceptions.append([digest,number,where,a,index])
                    continue
                hits[where].add((index,name))
                assert not matched or matched[-1][1]<=a
                assert any(lo<=a<z<=hi and kind=='outside' for lo,hi,kind,*_ in s['spans'])
                matched.append((a,z,index))
                summary[where+'Matches'] += 1
                summary[where+'Bytes'] += z-a
            for wrong in (tag-1,tag+1):
                for a,z,index,name in candidates(raw,wrong):
                    summary['tagShift'+str(wrong-tag)] += int((index,name) in doc)
            if matched:
                rows.append([digest,number,where,matched])
    if doc is not None:
        a,b = hits['cfg'],hits['rf']
        summary['configExclusive'] += len(a-b)
        summary['featureExclusive'] += len(b-a)
        summary['both'] += len(a&b)
        summary['missing'] += len(doc-(a|b))
        if doc != a|b:
            raise ValueError(('unmatched',digest,len(doc-(a|b))))


if __name__ == '__main__':
    root,maps,output=map(Path,sys.argv[1:])
    for part in inputs(root,maps):
        count(part)
    body = json.dumps(rows,separators=(',',':')).encode()
    output.write_bytes(gzip.compress(body,mtime=0))
    report = dict(counts=summary, unconfirmed=exceptions, keywordPrefix=tails,
                  noIds=old_forms, negativeIds=negative_ids, xml=xml_counts,
                  tagFrequency=tags, rangesSHA256=hashlib.sha256(body).hexdigest())
    print(json.dumps(report,indent=2,sort_keys=True))
