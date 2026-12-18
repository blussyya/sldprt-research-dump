"""Check CnfgObjs identifiers against the manager, feature XML and extrusion states."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import re
import struct
import sys

B = Path(__file__).resolve().parents[1]
for exp in ('EXP191','EXP195'):
    sys.path.insert(0, str(B/exp))
from manager import features, headers, inputs, manager, string, u16, u32
from parameters import keyword

PART = b'\xff\xff\x01\x00\x14\x00moPartConfigObject_c'
LINK = b'\xff\xff\x01\x00\x1b\x00moReferencedConfiguration_c'
WIDE = b'\xff\xfe\xff'
CONFIG = re.compile(r'Config-(\d+)-ResolvedFeatures$')


def owners(b, roles):
    starts = [2, *(m.start() for m in re.finditer(b'\x01\x80',b))]
    for a in starts:
        q = a+(len(PART) if a==2 else 2)
        if q+12>len(b):
            continue
        flag, ident = struct.unpack_from('<II',b,q)
        if flag not in (0,1) or not 0<ident<65536:
            continue
        yield dict(at=a,flagAt=q,feature=ident,flag=flag,roles=sorted(roles.get(ident,())),
                   shifted=[u32(b,q+4+j) in roles for j in (-2,2)])


def refs(b, configs):
    literal = b.find(LINK)
    if literal<0:
        return [],[]
    assert b.find(LINK,literal+len(LINK))<0
    first = literal+len(LINK)
    cand = []
    for m in re.finditer(re.escape(WIDE),b):
        a = m.start()
        if a<first:
            continue
        try:
            z,name = string(b,a)
        except (AssertionError,UnicodeDecodeError,struct.error,IndexError):
            continue
        if not name or name not in configs or z+14>len(b):
            continue
        ident, flags, zero, end = struct.unpack_from('<IIIH',b,z)
        expected, stamp = configs[name]
        cand.append(dict(
            at=literal if a==first else a-2,nameAt=a,nameEnd=z,expected=expected,
            id=ident,word=flags,zero=zero,nextWord=end,tag=0xffff if a==first else u16(b,a-2),
            prefixWord=None if a==first else u16(b,a-4),
            shifted=[u32(b,z+j)==expected for j in (-2,2)]))
    kinds = Counter(x['tag'] for x in cand if 0x8000<x['tag']<0xffff
                    and x['id']==x['expected'] and x['word']==2 and x['zero']==0)
    assert len(kinds)<=1
    chosen, other = [], []
    for r in cand:
        flag = r['tag']==0xffff or r['tag'] in kinds
        if flag and r['id']==r['expected'] and r['word']==2 and r['zero']==0 and r['nextWord'] in (0,8):
            chosen.append(r)
        elif flag:
            other.append(r)
    assert not chosen or chosen[0]['tag']==0xffff
    return chosen,other


def run(root,maps, state_path):
    C = Counter()
    seen, rows, empty = set(), [], []
    checks = {(s['file'],s['stream']):s['rows'] for s in json.loads(lzma.decompress(state_path.read_bytes()))}
    for f in inputs(root,maps):
        file, code = f['sha'], f['version']
        if file in seen:
            continue
        seen.add(file)
        S = {s['type']:s for s in f['streams']}
        if not (s := S.get('CnfgObjs')):
            continue
        C['streams']+=1
        b = s['data']
        if not b.startswith(PART,2):
            C['withoutPartClass']+=1
            assert b[:4]==bytes(4)
            form = b[4:]
            shape = {bytes(2):'twoAnsiEmpty', WIDE+bytes(1):'oneUnicodeEmpty',
                     (WIDE+bytes(1))*2:'twoUnicodeEmpty'}[form]
            C[shape]+=1
            empty.append(dict(file=file,code=code,stream=s['id'],bytes=len(b),shape=shape))
            continue
        C['typedStreams']+=1
        roles = defaultdict(set)
        for k in ('KeyWords','KeyWords__ZLB'):
            if k in S:
                for (i,_),r in keyword(S[k])[0].items():
                    if i>0 and r!='Configuration':
                        roles[i].add(r)
        F = list(owners(b,roles))
        try:
            hdr = headers(S['CMgrHdr2']['data'],code)[0]
        except (KeyError, AssertionError, struct.error, ValueError, IndexError):
            hdr = []
        hdrs = {r[6]:(r[4],r[5]) for r in hdr}
        try:
            mgr = {q[4]:q[3] for q in manager(S['CMgr']['data'])}
        except (KeyError, AssertionError, struct.error, ValueError, IndexError):
            mgr = {}
        tab = {}
        for kind in ('Features','Features__ZLB'):
            if kind in S:
                configs, _ = features(S[kind])
                tab.update({i:r.get('swName') for i,r in configs.items()})
        G,X = refs(b,hdrs)
        hdrname = {r[4]:r[6] for r in hdr}
        by_cfg = {}
        for x in f['streams']:
            if m:=CONFIG.search(x['name']):
                by_cfg[int(m[1])] = x['id']
        pairs = []
        for j,r in enumerate(G):
            cfg = r['id']
            r['cmgrAgrees'] = mgr.get(hdrname[cfg])==cfg
            r['featuresXMLAgrees'] = tab.get(cfg)==hdrname[cfg]
            hi = G[j+1]['at'] if j+1<len(G) else len(b)
            fields = defaultdict(list)
            for x in F:
                if r['nameEnd']+14<=x['at']<hi and 'Extrusion' in x['roles']:
                    fields[x['feature']].append(x)
            for x in checks.get((file,by_cfg.get(cfg)),()):
                if len(fields[x['id']])!=1:
                    continue
                y, = fields[x['id']]
                pairs.append(dict(config=cfg,feature=x['id'],at=y['flagAt'],objectFlag=y['flag'],
                                  archiveFlag=x['flag'],nativeHead=bool(x['heads'])))
        n = u16(b,0)
        C['typedFeatureCandidates']+=len(F)
        C['matchedFeatureCandidates']+=sum(bool(x['roles']) for x in F)
        C['declaredPartObjects']+=n
        C['streamsWithMatchingCount']+=n==len(F)
        C['featureShiftedEarly']+=sum(x['shifted'][0] for x in F)
        C['featureShiftedLate']+=sum(x['shifted'][1] for x in F)
        C['managerMatchedReferences']+=len(G)
        C['classesWithTypedButDifferentReference']+=bool(X)
        C['cmgrMatches']+=sum(x['cmgrAgrees'] for x in G)
        C['featuresXMLMatches']+=sum(x['featuresXMLAgrees'] for x in G)
        C['configurationShiftedEarly']+=sum(x['shifted'][0] for x in G)
        C['configurationShiftedLate']+=sum(x['shifted'][1] for x in G)
        for p in pairs:
            C['nativeSuppressionPairs']+=1
            C['nativeSuppressionEqual']+=p['objectFlag']==p['archiveFlag']==int(not p['nativeHead'])
        rows.append(dict(file=file,code=code,stream=s['id'],n=n,bytes=len(b),owners=F,refs=G,
                         otherTypedRefs=X,pairs=pairs))
    print(json.dumps(dict(counts=C,rows=sorted(rows,key=lambda x:x['file']),
                          empty=sorted(empty,key=lambda x:x['file'])),indent=1))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
