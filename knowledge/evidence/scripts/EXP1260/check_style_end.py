"""Read the Config-N style ending and compare its templates to saved properties."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET
import json
import lzma
import math
import re
import struct
import sys

S = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(S / f'EXP{n}') for n in (1217, 195, 551)]
from check_font_gap_packets import ENV, fonts, inputs
from cut_list_properties import string
from parameters import headers, keyword

LP = b'\xff\xff\x01\x00\x13\x00moLengthParameter_c'
LEGACY = {4700: 868, 5000: 868, 6000: 868, 7000: 876,
          8000: 898, 9000: 2, 10000: 14}
FOOTERS = {11000: 6, 12000: 14, 13000: 14, 14000: 2, 15000: 10,
           16000: 14, 17000: 18, 18000: 22, 19000: 22}
SHIFTS = (-4, -2, 2, 4)
MACRO = re.compile(r'%([^%]+)%')
FAMILY = re.compile(r'(?:(?:Contents|docProps)/)?Config-(\d+)(?:-(.*))?$')
THICKNESS = {'thickness', 'épaisseur', 'epaisseur', 'толщина', '厚度'}


def u16(b, p):
    return struct.unpack_from('<H', b, p)[0]


def u32(b, p):
    return struct.unpack_from('<I', b, p)[0]


def f64(b, p):
    return struct.unpack_from('<d', b, p)[0]


def read_prefix(b, a, code):
    spans = []
    templates = []

    def add(p, z, name):
        if p < z:
            spans.append([p, z, name])

    def text(p, name):
        t = string(b, p)
        if t is None:
            raise ValueError('style CString')
        add(t[0], t[1], name)
        return t[1], t[2]

    if code in LEGACY:
        q = a+LEGACY[code]-2
        if code <= 8000:
            if b[a:a+33] != struct.pack('<4I',1,0,0,0) + b'\0\x01' + bytes(15):
                raise ValueError('legacy numeric prefix')
            points = a+868-34
            if u32(b, points-4) != 5:
                raise ValueError('legacy numeric suffix')
            fields = struct.unpack_from('<8f', b, points)
            if not all(math.isfinite(v) and 0 < v < .01 for v in fields):
                raise ValueError('legacy numeric values')
        elif any(b[a:q]):
            raise ValueError('legacy scalar prefix')
        add(a, q, 'legacySettingFieldsUnknown')
    elif code in FOOTERS:
        if struct.unpack_from('<4I', b, a) != (0,0,0,1):
            raise ValueError('modern prefix words')
        p = a+16
        add(a, p, 'prefixFieldsUnknown')
        for _ in range(4):
            p, _ = text(p, 'namedSettingCString')
        z = p+16
        if struct.unpack_from('<4I', b, p) != (2,3,1,1):
            raise ValueError('modern middle words')
        add(p, z, 'middleFieldsUnknown')
        p, _ = text(z, 'namedSettingCString')
        if code >= 14000:
            z = p+16
            if struct.unpack_from('<4I', b, p) != (0,1,1,0):
                raise ValueError('template prefix words')
            add(p, z, 'templateLeadFieldsUnknown')
            p = z
            for _ in range(3):
                q, v = text(p, 'cutListTemplateCString')
                slots = MACRO.findall(v)
                if not slots or len(slots)*2 != v.count('%'):
                    raise ValueError('template placeholders')
                templates.append((p, q, slots))
                p = q
        q = p+FOOTERS[code]-2
        add(p, q, 'templateTrailerFieldsUnknown')
    else:
        return None
    return q, spans, templates


def read_params(b, q, code, n_override=None):
    entries, spans = [], []
    n = u16(b, q) if n_override is None else n_override
    if not 0 <= n <= 128:
        raise ValueError('length parameter count')
    if n_override is None:
        spans.append([q, q+2, 'lengthParameterCount'])
    p = q+2
    if not n:
        return p, spans, entries
    ref = None
    node = None
    for j in range(n):
        a = p
        if j == 0:
            if b.startswith(LP, p):
                p += len(LP)
                spans.append([a, p, 'lengthParameterDeclaration'])
            elif u16(b, p) >= 0x8000 and b.find(LP, 0, p) >= 0:
                ref = u16(b, p)
                p += 2
                spans.append([a, p, 'lengthParameterReuseTag'])
            else:
                raise ValueError('first length class or reusable tag')
        else:
            t = u16(b, p)
            if not 0x8000 <= t < 0xffff or ref is not None and t != ref:
                raise ValueError('length class tag')
            ref = t
            p += 2
            spans.append([a, p, 'lengthParameterClassTag'])
        t = u16(b, p)
        if not 0x8000 <= t < 0xffff or node is not None and t != node:
            raise ValueError('node class tag')
        node = t
        spans.append([p, p+2, 'lengthParameterNodeTag'])
        head = string(b, p+2)
        if head is None or not head[2]:
            raise ValueError('length parameter name')
        x, z, name = head
        spans.append([x, z, 'lengthParameterNameCString'])
        if b[z:z+12] != bytes.fromhex('0000000000000040ffffffff'):
            raise ValueError('length node fields')
        p = z+12
        if code >= 6000:
            if u32(b, p) not in (0,1):
                raise ValueError('length node word')
            p += 4
        spans.append([z, p, 'lengthParameterNodeFieldsUnknown'])
        if code >= 10000:
            t = string(b, p)
            if t is None:
                raise ValueError('length parameter note')
            spans.append([t[0], t[1], 'lengthParameterFollowingCString'])
            p = t[1]
        if u16(b, p) or not math.isfinite(f64(b, p+2)) or b[p+10]:
            raise ValueError('length value fields')
        spans.extend([[p,p+2,'lengthParameterValueLeadUnknown'],
                      [p+2,p+10,'lengthParameterValueMetres'],
                      [p+10,p+11,'lengthParameterEndUnknown']])
        entries.append((a,p+2,name))
        p += 11
    return p, spans, entries


def props(part):
    out = {}
    for s in part['streams']:
        m = FAMILY.fullmatch(s['name'])
        if m is None or m[2] != 'Cutlist-Properties.xml':
            continue
        b = s['data']
        if b'<!DOCTYPE' in b:
            continue
        try:
            root = ET.fromstring(b)
        except (ValueError, ET.ParseError):
            continue
        d = out.setdefault(int(m[1]), {})
        for el in root.findall('./Feature/CustomProperty'):
            name = el.get('Name')
            if name:
                d.setdefault(name.strip().casefold(), set()).add(el.text)
    return out


def get_keyword_witness(part):
    s = next((s for s in part['streams'] if s['type'].startswith('KeyWords')), None)
    mgr = next((s for s in part['streams'] if s['type']=='CMgrHdr2'), None)
    if s is None or mgr is None:
        return None
    try:
        if b'<!DOCTYPE' in s['data']:
            return None
        records, labels = keyword(s)
        active, = [r[4] for r in headers(mgr['data'], part['version'])[0] if r[3]]
    except (ValueError, struct.error, ET.ParseError, AssertionError, UnicodeError, IndexError):
        return None
    return active, records, labels


def dims(witness, cfg, name, number):
    if witness is None or witness[0] != cfg:
        return None
    _, features, labels = witness
    spellings = set()
    kinds = set()
    for (_, label), kind in features.items():
        ending = name+'@'+label
        if ending in labels:
            spellings.update(labels[ending])
            kinds.add(kind)
    if len(spellings) != 1:
        return None
    raw, = spellings
    raw = raw.replace(',', '.')
    try:
        value = float(raw)
    except ValueError:
        return None
    bar = .5 * 10**(-len(raw.partition('.')[2]))
    scales = [.001,.0254,.01,1.]
    ok = [j for j,s in enumerate(scales) if abs(value*s-number) <= bar*s]
    return [len(kinds), any('sheetmetal' in re.sub('[^a-z]', '', k.lower()) for k in kinds),ok]


def layout(b, a, code, en):
    p, fields, templates = read_prefix(b, a, code)
    z, tail, entries = read_params(b, p, code)
    if z != en or not b.startswith(ENV, z):
        raise ValueError('environment boundary')
    fields += tail
    fields.append([en, en+len(ENV),'environmentDeclaration'])
    return p,z,fields,templates,entries


def main(root, maps, output, missing):
    seen = set()
    counts = defaultdict(Counter)
    rows = []
    rejects = []
    if missing.name == '-':
        want = {}
    else:
        want = {(h,i):a for h,i,a in json.loads(lzma.decompress(missing.read_bytes()))}
    for part in inputs(root,maps):
        d,c = part['sha'],part['version']
        if d in seen:
            continue
        seen.add(d)
        xml = props(part)
        key = None
        for s in part['streams']:
            if s['type'] != 'Config-N' or c not in LEGACY and c not in FOOTERS:
                continue
            i,b=s['id'],s['data']
            m=FAMILY.fullmatch(s['name'])
            cfg=int(m[1]) if m is not None else None
            f=fonts(b,c)
            if not f:
                continue
            ends = [f[-1][1]]
            if (d,i) in want and want[d,i] not in ends:
                ends += [want[d,i]]
            for a in ends:
                en=b.find(ENV,a)
                if en < 0:
                    continue
                T=counts[c]
                T['candidateStyleEnds'] += 1
                try:
                    p,z,fields,templates,entries = layout(b,a,c,en)
                except (TypeError, ValueError, struct.error, IndexError, AssertionError) as err:
                    rejects.append([d,i,c,a,en,str(err)])
                    continue
                T['validStyleEnds'] += 1
                T['styleEndsWithTemplates'] += bool(templates)
                T['styleEndsWithLengthParameters'] += bool(entries)
                T['lengthParameters'] += len(entries)
                T['templateCStrings'] += len(templates)
                T['bytes'] += z-a
                for shift in SHIFTS:
                    try:
                        layout(b,a+shift,c,en)
                    except (TypeError, ValueError, struct.error, IndexError, AssertionError):
                        continue
                    T['shiftedStyleEnds'] += 1
                for n in (len(entries)-1,len(entries)+1):
                    try:
                        k,_,_=read_params(b,p,c,n)
                    except (ValueError, struct.error, IndexError):
                        continue
                    T['wrongLengthCountFits'] += k==en
                here = xml.get(cfg)
                other = set().union(*(r for j,r in xml.items() if j != cfg))
                checks = []
                for x,y,slots in templates:
                    words=[s.strip().casefold() for s in slots]
                    hits=[j for j,w in enumerate(words) if here is not None and w in here]
                    cross=[j for j,w in enumerate(words) if w in other]
                    if here:
                        T['templatesWithXMLProperties']+=1
                        T['exactPropertyNameComparisons']+=len(words)
                        T['exactPropertyNameMatches']+=len(hits)
                        T['prefixChangedControlMatches']+=sum(w+'x' in here for w in words)
                    checks.append([x,y,len(words),hits,cross])
                lengths=[]
                if entries and key is None:
                    key = get_keyword_witness(part)
                for x,p0,name in entries:
                    value=f64(b,p0)
                    role=name.strip().casefold() in THICKNESS
                    proof=dims(key,cfg,name,value)
                    if proof:
                        T['keywordDimensionsCompared']+=1
                        T['keywordDimensionMatches']+=bool(proof[-1])
                        T['keywordSheetMatches']+=bool(proof[-1]) and proof[1]
                        T['keywordThicknessNamedMatches']+=bool(proof[-1]) and role
                    T['thicknessSpellings']+=role
                    lengths.append([x,p0,role,proof])
                rows.append([d,i,c,a,en,p,fields,checks,lengths,
                             sha256(b[a:p]).hexdigest(),bool(here)])
    total=sum(counts.values(),Counter())
    for label in ('shiftedStyleEnds','wrongLengthCountFits'):
        total.setdefault(label,0)
    out=dict(totals=total, bySaveCode=counts, rows=sorted(rows), rejects=sorted(rejects))
    output.write_text(json.dumps(out,sort_keys=True,separators=(',',':'))+'\n')


if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
