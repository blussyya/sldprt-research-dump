"""EXP-191. Join configuration manager headers to configuration streams."""
import gzip
import hashlib
import json
import re
import struct
import sys
import zlib
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE/'EXP183'))
from arrays import inputs, u16, u32

HDR = b'\xff\xff\x01\x00\x13\x00dmConfigMgrHeader_c'
ROW = b'\xff\xff\x01\x00\x10\x00dmConfigHeader_c'
MGR = b'\xff\xff\x01\x00\x14\x00moConfigurationMgr_c'
PART = b'\xff\xff\x01\x00\x15\x00moPartConfiguration_c'
NODE = b'\xff\xff\x01\x00\x0c\x00moNodeName_c'
CFG = re.compile(r'(?:Contents/)?Config-(\d+)$', re.I)
PARTITION = re.compile(r'(?:Contents/)?Config-(\d+)-Partition$', re.I)
MODEL = re.compile(r'(?:Contents/)?Config-(\d+)(?:-ModelHeader)?$', re.I)


def string(b, p):
    n = b[p]
    p += 1
    wide = False
    if n == 255:
        n = u16(b, p)
        p += 2
        if n == 0xfffe:
            wide = True
            n = b[p]
            p += 1
            if n == 255:
                n = u16(b, p)
                p += 2
        if n == 65535:
            n = u32(b, p)
            p += 4
    z = p+n*(2 if wide else 1)
    assert z <= len(b)
    return z, b[p:z].decode('utf-16le' if wide else 'latin-1')


def headers(b, code):
    assert b.startswith(HDR) and b[27:49] == ROW
    count = u16(b, 25)
    p = 49
    rows = []
    width = 0 if code == 3400 else 4 if code <= 11000 else 8 if code == 12000 else 16
    footer = ((0,) if code == 3400 else (4,) if code <= 10000 else (12,) if code <= 13000
              else (8, 12) if code == 14000 else (8,))
    for j in range(count):
        start = p
        flag = u32(b, start)
        assert flag in (0, 1)
        q, name = string(b, start+4)
        ident, stamp = struct.unpack_from('<II', b, q)
        q, alias = string(b, q+8)
        x1, x2 = struct.unpack_from('<II', b, q)
        q, label = string(b, q+8)
        q, detail = string(b, q)
        p = q+width
        rows.append([start, q, p, flag, ident, stamp, name, alias, x1, x2])
        if j+1 < count:
            assert b[p:p+2] == b'\x03\x80'
            p += 2
    assert len(b)-p in footer
    return rows, p


def manager(b):
    assert b.startswith(MGR)
    positions = [m.start() for m in re.finditer(re.escape(PART), b)]
    assert len(positions) == 1
    a = positions[0]
    p = a+len(PART)
    if b.startswith(NODE, p):
        p += len(NODE)
        tag = b'\x03\x80\x05\x80'
    else:
        assert b.startswith(NODE, len(MGR)) and b[p:p+2] == b'\x03\x80'
        p += 2
        tag = b'\x05\x80\x03\x80'
    pts = [(a, p)]
    for m in re.finditer(re.escape(tag+b'\xff\xfe\xff'), b[p:]):
        pts.append((p+m.start(), p+m.start()+4))
    cfg = []
    for a, q in pts:
        z, name = string(b, q)
        info = struct.unpack_from('<III', b, z)
        cfg.append([a,q,z+12,info[2],name,info[0],info[1]])
    return cfg


def features(s):
    data = s['data']
    if s['type'].endswith('__ZLB'):
        data = b''.join(zlib.decompress(data[a+8:z]) for part in s['parts']
                        for a,z,*_ in part['chunks'])
    tree = ET.fromstring(data)
    configs = {int(j.get('swID')):j.attrib for j in tree.iter()
               if j.tag.endswith('}swConfiguration') and 'swID' in j.attrib}
    models = {int(j.get('swConfigurationId')):j.attrib for j in tree.iter()
              if j.tag.endswith('}swModel') and 'swConfigurationId' in j.attrib}
    return configs, models


def check(root, maps):
    by_code = defaultdict(Counter)
    raw, failures, disagreements = [], [], []
    seen = set()
    for f in inputs(root, maps):
        d,code=f['sha'][:8],f['version']
        if d in seen:
            continue
        seen.add(d)
        s = {t['type']:t for t in f['streams']}
        k = by_code[code]
        main, cm = s.get('CMgrHdr2'), s.get('CMgr')
        if not main:
            k['withoutHeader'] += 1
        if not cm:
            k['withoutManager'] += 1
        try:
            rows, tail = headers(main['data'],code) if main else ([],0)
            cfg = manager(cm['data']) if cm else []
        except (AssertionError, struct.error, UnicodeError, IndexError) as e:
            import traceback
            failures.append([d, code, traceback.extract_tb(e.__traceback__)[-1].lineno, str(e)])
            continue
        if cfg:
            k['managerFiles'] += 1
            k['managerNames'] += len(cfg)
            k['managerNameBytes'] += sum(x[2]-x[0] for x in cfg)
            k['managerPriorDeclaration'] += cfg[0][0] == 217
        if not rows:
            continue
        assert cm and cfg
        k['headerFiles'] += 1
        k['headerRows'] += len(rows)
        k['headerBytes'] += main['n']
        k['rowTrailerBytes'] += sum(z-q for _,q,z,*_ in rows)
        k['finalTrailerBytes'] += main['n']-tail
        k['sameAlias'] += sum(name==alias for *_,name,alias,x1,x2 in rows)
        k['singleton'] += len(rows)==1
        k['multi'] += len(rows)>1
        assert len({i for _,_,_,_,i,*_ in rows}) == len(rows)
        assert len({(i, name) for _,_,_,i,name,*_ in cfg}) == len(cfg)
        assert {(i,n) for _,_,_,_,i,_,n,*_ in rows} == {(i,n) for _,_,_,i,n,*_ in cfg}
        active, = [r for r in rows if r[3]]
        k['managerActiveFirst'] += (cfg[0][3], cfg[0][4]) == (active[4], active[6])
        k['sameRowOrder'] += [r[4] for r in rows] == [r[3] for r in cfg]
        models = {}
        for t in f['streams']:
            m = MODEL.fullmatch(t['name'])
            if m and t['type']=='Config-N-ModelHeader':
                models[int(m[1])] = t['data']
        for kind, pattern in [('config', CFG), ('partition', PARTITION)]:
            avail = {int(m[1]) for t in f['streams'] if (m := pattern.fullmatch(t['name']))}
            if avail:
                k[kind+'Sets'] += 1
                k[kind+'WithActive'] += active[4] in avail
                if active[4] not in avail:
                    disagreements.append([d, kind, active[4], sorted(avail)])
        h = s.get('Header2')
        match = sorted(i for i,hdr in models.items() if h and h['data']==hdr)
        k['withModelHeaders'] += bool(models and h)
        k['header2SameUnique'] += match==[active[4]]
        k['header2OtherUnique'] += len(match)==1 and active[4] not in match
        k['header2NoMatch'] += bool(models and h and not match)
        m = s.get('ModelStamps')
        stamps = struct.unpack('<III',m['data']) if m and m['n']==12 else None
        if stamps:
            for j,stamp in enumerate(stamps):
                matched = [r[4] for r in rows if r[5]==stamp]
                if matched==[active[4]]:
                    k[f'stamp{j}SameUnique'] += 1
                elif active[4] in matched:
                    k[f'stamp{j}Ambiguous'] += 1
                    disagreements.append([d, 'stamp', j, active[4], matched])
        names = set()
        for t in f['streams']:
            if not t['type'].endswith('.xml'):
                continue
            if b'SW-Configuration Name' not in t['data']:
                continue
            p = ET.fromstring(t['data'])
            names.update(''.join(x.itertext()) for x in p.iter()
                         if x.tag.split('}')[-1]=='property'
                         and x.attrib.get('name')=='SW-Configuration Name')
        k['propertyAvailable'] += bool(names)
        k['propertySame'] += names=={active[6]}
        if names and names!={active[6]}:
            disagreements.append([d, 'property', len(names), active[4], active[6] in names])
        feature = s.get('Features', s.get('Features__ZLB'))
        if feature:
            cc, mm = features(feature)
            k['featureXmlAvailable'] += 1
            k['featureXmlSameIdSet'] += set(cc)=={r[4] for r in rows}
            for a,q,z,flag,i,stamp,name,alias,x1,x2 in rows:
                if i in cc:
                    cfgxml = cc[i]
                    k['featureXmlRow'] += 1
                    k['featureXmlSameName'] += cfgxml.get('swName')==name
                    k['featureXmlSameActive'] += (cfgxml.get('swMostRecentConfiguration')=='YES')==bool(flag)
                    if cfgxml.get('swConfigurationNeedsUpdate') in ('YES','NO'):
                        k['needsUpdateChecked'] += 1
                        k['needsUpdateSameWord'] += (cfgxml['swConfigurationNeedsUpdate']=='YES')==x2
                if i in mm:
                    if 'swLastModifiedStamp' in mm[i]:
                        k['featureXmlStampChecked'] += 1
                        k['featureXmlStampSame'] += int(mm[i]['swLastModifiedStamp'])==stamp
                    if 'swConfigurationFlags' in mm[i] and z-q>=4:
                        k['featureXmlFlagsChecked'] += 1
                        k['featureXmlFlagsSame'] += int(mm[i]['swConfigurationFlags'])&0xffffffff==u32(main['data'],q)
        raw.append([d, main['id'], cm['id'], tail, main['n'], [r[:6] for r in rows],
                    [r[:4] for r in cfg], match])
    return dict(byCode=by_code, disagreements=disagreements, failures=failures),raw


def main(root, maps, dest):
    report, rows = check(root, maps)
    data = json.dumps(rows, separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(data, mtime=0))
    print(json.dumps(dict(**report, rangesSHA256=hashlib.sha256(data).hexdigest()),
                     sort_keys=True,indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
