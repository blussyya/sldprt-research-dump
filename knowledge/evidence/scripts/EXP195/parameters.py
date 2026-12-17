"""EXP-195. Compare named parameter payloads with the saved PMI and keyword index."""
import gzip
import hashlib
import json
import math
import re
import struct
import sys
import zlib
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

BASE = Path(__file__).resolve().parent.parent
for exp in ('EXP170', 'EXP172', 'EXP191'):
    sys.path.insert(0, str(BASE/exp))
from databases import database
from manager import headers
from names import candidates, features_tag, inputs

CONFIG = re.compile(r'(?:Contents/)?Config-(\d+)-ResolvedFeatures$')
NODE = b'\xff\xfe\xff'
TAIL = b'\0'*4+NODE+b'\0'*3
NUMBER = re.compile(r'(R|<MOD-DIAM>)?([-+]?[0-9]+(?:[,.][0-9]+)?)(°?)')
ID = re.compile(rb'<objID=(\d+)>')


def keyword(s):
    raw = s['data']
    if s['type'].endswith('__ZLB'):
        raw = b''.join(zlib.decompress(raw[a+8:z]) for p in s['parts']
                       for a,z,*_ in p['chunks'])
    items, labels = {}, defaultdict(set)
    for e in ET.fromstring(raw if raw.startswith(b'<') else raw[1:]).iter():
        if e.get('Name') and e.get('id'):
            name = e.get('Name')
            items[(int(e.get('id')),name)] = e.tag
            for v in e.findall('Dimension'):
                if v.get('Name') and v.text and NUMBER.fullmatch(v.text):
                    labels[v.get('Name')+'@'+name].add(v.text)
    return items, labels


def short(b, tag, code):
    lead = struct.pack('<H',tag)+NODE
    for m in re.finditer(re.escape(lead)+rb'([\x02-\x08])D\x00(?:[0-9]\x00)+', b):
        a,q=m.span()
        if (q-a-6)//2 != m[1][0]:
            continue
        name = b[a+6:q].decode('utf-16le')
        if b[q:q+7] != bytes(7) or b[q+7] not in (0x40,0x50) or b[q+8:q+12]!=b'\xff'*4:
            continue
        extra = TAIL if code>=10000 else bytes(2)
        value = q+12+len(extra)
        if b[q+12:value]!=extra or value+19>len(b):
            continue
        yield a,q,value,name


def measure(b, rows, typ, values, words, stats, kinds):
    f64s = [struct.unpack_from('<d', b,v)[0] for _,_,v,_ in rows]
    u32s = [struct.unpack_from('<I', b,v)[0] for _,_,v,_ in rows]
    if len(words)==1:
        raw, = words
        mark,x,deg = NUMBER.fullmatch(raw).groups()
        x = x.replace(',','.')
        precision = len(x.partition('.')[2])
        bar = (0.5*10**(-precision)+1e-10)
        magnitude = float(x)
        lengths = [.001,.0254,.01,1.]
        scales = [math.pi/180] if deg else lengths
        stats['keywordComparable'] += 1
        stats['keywordWithCandidate'] += any(abs(y-magnitude*scale)<=bar*scale
                                            for y in f64s for scale in scales)
    if not values:
        return []
    if len(values)!=1:
        stats['ambiguousPMI'] += 1
        return []
    subtype,y,ident = next(iter(values))
    k = kinds[subtype or 'blank']
    k['comparable'] += 1
    k['comparableSketch'] += typ=='Sketch'
    stats['pmiCompared'] += 1
    f = [j for j,x in enumerate(f64s) if abs(x-y)<=1e-12]
    n = [j for j,x in enumerate(u32s) if x==y] if not subtype else []
    k['f64Match'] += bool(f)
    k['u32Match'] += bool(n)
    k['eitherWidth'] += bool(f or n)
    k['bothWidths'] += bool(f and n)
    k['exactFloat'] += any(x==y for x in f64s)
    k['firstQualifies'] += 0 in f
    k['lastQualifies'] += len(rows)-1 in f
    k['uniqueFloat'] += len(f)==1
    k['nonzeroExpected'] += bool(y)
    stats['pmiMatched'] += bool(f or n)
    for shift in (-2,2):
        hit = any(abs(struct.unpack_from('<d',b,v+shift)[0]-y)<=1e-12 for _,_,v,_ in rows)
        k['shift%+d'%shift] += hit
        k['shiftNonzero%+d'%shift] += hit and bool(y)
    good = ([(j,8) for j in f if f64s[j]==y]+[(j,4) for j in n]) if not (f and n) else []
    if not y:
        return []
    for j,width in good:
        v=rows[j][2]
        token = struct.unpack_from('<I', b,v+width+3)[0]
        if ident:
            k['nonzeroAnnotationIDs'] += 1
            k['matchAnnotationID'] += ident==token
    return good if len(good)==1 else []


def main(root, maps):
    summary = Counter()
    codes = defaultdict(Counter)
    kinds = defaultdict(Counter)
    files = []
    seen = set()
    for f in inputs(root,maps):
        digest,code=f['sha'],f['version']
        if digest in seen:
            continue
        seen.add(digest)
        ss = {t['type']:t for t in f['streams']}
        key = ss.get('KeyWords',ss.get('KeyWords__ZLB'))
        mgr = ss.get('CMgrHdr2')
        if not key or not mgr:
            summary['withoutJoinStreams'] += 1
            continue
        names,words = keyword(key)
        active, = [r[4] for r in headers(mgr['data'],code)[0] if r[3]]
        pmi = ss.get('PMISemanticDataDB')
        dim = defaultdict(set)
        if pmi:
            for v in database(pmi,Counter())[0].values():
                if b'cadText' in v and len(v[b'dimItems'])==1:
                    data=v[b'dimItems'][0]
                    ident = ID.fullmatch(v[b'iDString'])
                    dim[v[b'cadText'].decode('utf-8')].add((data[b'dimSubType'].decode(),
                                                          data[b'value'],int(ident[1]) if ident else 0))
        stats = codes[code]
        stats['pmiFiles'] += bool(dim)
        stats['differentPmiLabels'] += len(dim)
        for s in f['streams']:
            m = CONFIG.fullmatch(s['name'])
            if not m:
                continue
            b=s['data']; tag=features_tag(b)
            hits = {a:(name, names[n,name]) for a,_,n,name in candidates(b,tag) if (n,name) in names}
            active_stream = int(m[1])==active
            stats['activeArchive' if active_stream else 'otherArchive'] += 1
            groups = defaultdict(list)
            prior = None
            points = [(row[0],row) for row in short(b,tag,code)]
            events = sorted(points+[(a,None) for a in hits],key=lambda pair:pair[0])
            records = []
            for a,row in events:
                if row is None:
                    prior=hits[a]
                    continue
                _,q,value,name = row
                scope=prior or ('','')
                groups[(name+'@'+scope[0],scope[1])].append((a,q,value,len(records)))
                records.append([a,q,value,0])
                stats['shortNodes'] += 1
                stats['flag50'] += b[q+7]==0x50
            if active_stream:
                for (label,typ),rows in groups.items():
                    for j,width in measure(b,rows,typ,dim.get(label,set()),words.get(label,set()),stats,kinds):
                        records[rows[j][3]][3] = width
                        stats['uniquelyCheckedPayload'+str(width)] += 1
            if records:
                files.append([digest,s['id'],records])
    return dict(summary=summary, codes=codes,kinds=kinds,files=len(seen)),files


if __name__ == '__main__':
    root,maps,output=map(Path,sys.argv[1:])
    data,rows=main(root,maps)
    body=json.dumps(rows,separators=(',',':')).encode()
    output.write_bytes(gzip.compress(body,mtime=0))
    data['rangesSHA256']=hashlib.sha256(body).hexdigest()
    print(json.dumps(data,sort_keys=True,indent=2))
