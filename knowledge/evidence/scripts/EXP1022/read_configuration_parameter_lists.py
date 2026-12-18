"""Check counted parameter lists and separate preceding and following owners."""
from collections import Counter, defaultdict
from decimal import Decimal
import hashlib
import json
import lzma
import math
from pathlib import Path
import re
import struct
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

B = Path(__file__).resolve().parents[1]
for exp in ('EXP191','EXP195'):
    sys.path.insert(0,str(B/exp))
from manager import headers, inputs, string, u16
from parameters import keyword

PAIR = b'\xff\xff\x01\x00\x18\x00moParameterNameValuePair'
WIDE = b'\xff\xfe\xff'
TAIL = struct.pack('<IId',0,1,-1)
TABLE_FILE = '118a3cb0'
NATIVE = re.compile(r'Config-(\d+)-ResolvedFeatures$')
NS = {'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}


def table(path):
    with ZipFile(path) as z:
        assert sum(v.file_size for v in z.infolist())<1_000_000
        ids = [''.join(e.itertext()) for e in ET.fromstring(z.read('xl/sharedStrings.xml'))]
        lines = []
        sheet = ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
        for x in sheet.findall('.//x:row',NS):
            row = {}
            for c in x.findall('x:c',NS):
                v = c.find('x:v',NS)
                if v is None or v.text is None:
                    continue
                key = re.match('[A-Z]+',c.get('r'))[0]
                row[key] = ids[int(v.text)] if c.get('t')=='s' else v.text
            lines.append(row)
    states = {n[8:].casefold():k for k,n in lines[1].items() if n.startswith('$STATUS@')}
    params = {n.casefold():k for k,n in lines[1].items() if '@' in n and not n.startswith('$')}
    return states,params,{x['A']:x for x in lines[2:] if 'A' in x}


def item(b,p,literal,tag):
    if p==literal:
        q = p+len(PAIR)
    elif p>literal and tag and b[p:p+2]==tag:
        q = p+2
    else:
        return
    if b[q:q+3]!=WIDE:
        return
    try:
        z,name = string(b,q)
    except (IndexError,struct.error,UnicodeDecodeError,AssertionError):
        return
    if not name or not name.isprintable() or b[z+8:z+24]!=TAIL:
        return
    val, = struct.unpack_from('<d',b,z)
    if math.isfinite(val):
        return p,q,z,z+24,name,val


def run(root,maps,source,native,book):
    A = {s['file']:s for s in json.loads(lzma.decompress(source.read_bytes()))['rows']}
    N = {(s['file'],s['stream']):s['rows'] for s in json.loads(lzma.decompress(native.read_bytes()))}
    states,params,work = table(book)
    seen = set()
    C, rows = Counter(), []
    for f in inputs(root,maps):
        file = f['sha']
        r = A.get(file)
        if r is None or file in seen:
            continue
        seen.add(file)
        code = f['version']
        S = {s['type']:s for s in f['streams']}
        b = S['CnfgObjs']['data']
        literal = b.find(PAIR)
        if literal<0:
            continue
        assert b.find(PAIR,literal+len(PAIR))<0
        keyword_names = defaultdict(set)
        for k in ('KeyWords','KeyWords__ZLB'):
            if k in S:
                for (i,n),role in keyword(S[k])[0].items():
                    if role!='Configuration':
                        keyword_names[i].add(n)
        cfg_names = {x[4]:x[6] for x in headers(S['CMgrHdr2']['data'],code)[0]}
        cfg_streams = {int(m[1]):s['id'] for s in f['streams'] if (m:=NATIVE.search(s['name']))}
        groups = r['refs']
        is_table = file.startswith(TABLE_FILE)
        if is_table:
            assert set(work)==set(cfg_names.values())
        prefixes = [(x,x['flagAt']+12) for x in r['owners']
                    if b[x['flagAt']+8:x['flagAt']+12]==bytes(4)]
        tags = Counter()
        for x,p in prefixes:
            q = p+2
            if q+5>len(b) or not 1<=u16(b,p)<=100:
                continue
            raw = b[q:q+2]
            if 0x8000<int.from_bytes(raw,'little')<0xffff and item(b,q,literal,raw):
                tags[raw]+=1
        tag, = tags
        R, U, H = [], [], []
        for x,p in prefixes:
            if p+2>len(b):
                continue
            n,q = u16(b,p),p+2
            if not 1<=n<=100 or not item(b,q,literal,tag):
                continue
            found = []
            for j in range(n):
                m = item(b,q,literal,tag)
                assert m is not None
                found.append(m)
                q = m[3]
            assert not item(b,q,literal,tag)
            assert item(b,found[-1][0],literal,tag)
            C.update({'parents':1,'items':n,'extraItemRejected':1,'oneFewerRejected':1})
            ix = next((j for j,g in enumerate(groups) if g['at']>=q),None)
            config = groups[ix]['id'] if ix is not None else None
            names = keyword_names[x['feature']]
            for start,name_at,value_at,stop,name,val in found:
                v = dict(feature=x['feature'],nextLink=config,parent=x['at'],countAt=p,count=n,
                         at=start,nameAt=name_at,valueAt=value_at,stop=stop)
                col_set = {params[y] for feat in names if (y:=(name+'@'+feat).casefold()) in params}
                if is_table and ix is not None and len(col_set)==1:
                    col, = col_set
                    v['matches'] = {}
                    for step in (-2,-1,0,1,2):
                        if not 0<=ix+step<len(groups):
                            continue
                        j = groups[ix+step]['id']
                        if col not in work[cfg_names[j]]:
                            continue
                        want = float(Decimal(work[cfg_names[j]][col])/1000)
                        err = abs(val-want)
                        v['matches'][step] = err<=1e-10
                        C['tableCompared'+str(step)]+=1
                        C['tableMatched'+str(step)]+=err<=1e-10
                        if step==0:
                            v['errorMetres'] = err
                            C['tableBitExact']+=struct.pack('<d',val)==struct.pack('<d',want)
                            C['tableShiftEarly']+=abs(struct.unpack_from('<d',b,value_at-2)[0]-want)<=1e-10
                            C['tableShiftLate']+=abs(struct.unpack_from('<d',b,value_at+2)[0]-want)<=1e-10
                R.append(v)
        for x in r['owners']:
            ix = next((j for j,g in enumerate(groups) if g['at']>x['at']),None)
            if ix is None:
                continue
            fid, actual = x['feature'], x['flag']
            names = keyword_names[fid]
            for step in (-1,0,1):
                if not 0<=ix+step<len(groups):
                    continue
                cfg = groups[ix+step]['id']
                if is_table:
                    cols = {states[y] for n in names if (y:=n.casefold()) in states}
                    if len(cols)==1:
                        col, = cols
                        if (token:=work[cfg_names[cfg]].get(col)) in ('U','NI'):
                            flag = int(token=='U')
                            C['statusCompared'+str(step)]+=1
                            C['statusMatched'+str(step)]+=actual==flag
                            if step==0:
                                C['statusSuppressed']+=flag
                                U.append(dict(config=cfg,feature=fid,at=x['flagAt'],flag=actual,tableFlag=flag))
                for y in N.get((file,cfg_streams.get(cfg)),()):
                    if y['id']!=fid:
                        continue
                    C['nativeCompared'+str(step)]+=1
                    agrees = actual==y['flag']==int(not y['heads'])
                    C['nativeMatched'+str(step)]+=agrees
                    if step==0:
                        H.append(dict(config=cfg,feature=fid,at=x['flagAt'],flag=actual,nativeFlag=y['flag'],
                                      nativeHead=bool(y['heads'])))
        rows.append(dict(file=file,code=code,stream=r['stream'],literal=literal,tag=int.from_bytes(tag,'little'),
                         parameters=R,states=U,native=H))
    assert C['tableCompared0']==1160 and C['tableCompared0']==C['tableMatched0']
    assert C['statusCompared0']==580 and C['statusCompared0']==C['statusMatched0']
    print(json.dumps(dict(counts=C,tableDigest=hashlib.sha256(book.read_bytes()).hexdigest(),
                          rows=sorted(rows,key=lambda r:r['file'])),indent=1))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
