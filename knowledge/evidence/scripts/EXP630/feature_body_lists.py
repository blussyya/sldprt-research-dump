"""EXP-630. Check counted lists in swept-feature headers."""
import argparse
import hashlib
import json
import lzma
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183,203,624)]
from arrays import inputs, u16, u32
from feature_nodes import body, candidates, features_tag, xml
from literal_feature_classes import TAG

CLASSES = {'moICE_c','moExtrusion_c','moCut_c','moRevolution_c','moLoft_c','moBossLoft_c',
           'moMultiContourExtrusion_c','moBlend_c'}
ERR = (AssertionError,IndexError,KeyError,struct.error,UnicodeError,ValueError)


def declaration(n):
    return struct.pack('<3H',65535,1,len(n))+n.encode()


CHOOSER = declaration('moPerBodyChooserData_c')
SCOPE = declaration('moCompSolidBody_c')


def header(b,a,z):
    if a+36>z:
        return
    p0,p1,p2,marker,key,n = struct.unpack_from('<IHIHHI',b,a)
    if (p0,p1,p2,marker)!=(0,0,1,1) or not 1<=key<=16384 or n>128:
        return
    q = a+18+4*n
    if q+14>z:
        return
    tagged = tuple(struct.iter_unpack('<2H',b[a+18:q]))
    if any(x!=1 or not 1<=y<=16384 for x,y in tagged):
        return
    count = u32(b,q+2)
    r = q+6
    tail = r+4*count
    if count==0 or count>2048 or tail+10>z:
        return
    local_keys = struct.unpack_from(f'<{count}I',b,r)
    if len(set(local_keys))!=count or any(not 100<=k<=1000000 for k in local_keys):
        return
    three,scope = struct.unpack_from('<2I',b,tail)
    stop = tail+8
    if three!=3:
        return
    if scope==0:
        if not b.startswith(CHOOSER,stop+8) or struct.unpack_from('<IH',b,stop)!=(1,1):
            return
        if not 1<=u16(b,stop+6)<=6:
            return
        return q,r,tail,stop,stop+8+len(CHOOSER),tagged,local_keys,scope
    if scope==1 and u16(b,stop) in (1,2) and b.startswith(SCOPE,stop+2):
        return q,r,tail,stop,stop+2+len(SCOPE),tagged,local_keys,scope


def main(root,maps,out):
    stats = Counter()
    by_code = defaultdict(Counter)
    widths = defaultdict(Counter)
    verified = set()
    rows = []
    for f in inputs(root,maps):
        d,code=f['sha'][:8],f['version']
        s0={s['type']:s for s in f['streams']}
        key=s0.get('KeyWords') or s0.get('KeyWords__ZLB')
        if key is None:
            continue
        named={(int(v.get('id')),v.get('Name')):v.tag for v in xml(key)
               if v.get('id') and v.get('Name')}
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            i,b=s['id'],s['data']
            declared = {}
            for m in TAG.finditer(b):
                literal = m[3].decode()
                if m[2][0]==len(m[3]) and literal in CLASSES:
                    declared[m.end()] = literal
            if not declared:
                continue
            try:
                names=[(p,q,id,named[id,n]) for p,q,id,n in candidates(b,features_tag(b)) if (id,n) in named]
            except ERR:
                continue
            for j,(p,q,ident,role) in enumerate(names):
                cls=declared.get(p)
                if cls is None:
                    continue
                stats['declaredSweepFeatureHeads'] += 1
                z=names[j+1][0] if j+1<len(names) else len(b)
                try:
                    base,_ = body(b,q,z,code)
                except ERR:
                    continue
                if base is None:
                    continue
                stats['checkedNameNodeTail'] += 1
                offset = 4 if code<10000 else 8 if code==10000 else 12
                a = base[3]+offset
                if not (v := header(b,a,z)):
                    continue
                q,r,tail,stop,end,tagged,local,scope = v
                stats['verifiedHeaders'] += 1
                stats['headersWithMoreThanOneListWord'] += len(local)>1
                stats['allListWordsConsecutive'] += list(local)==list(range(local[0],local[0]+len(local)))
                stats['startsAt101'] += local[0]==101
                stats['includesCurrentFeatureId'] += ident in local
                stats['zeroScopeHasLiteralChooser'] += scope==0
                stats['oneScopeHasLiteralSolidBodyReference'] += scope==1
                stats['shiftedHeaderMatches'] += sum(bool(header(b,a+h,z)) for h in (-2,2))
                by_code[code]['headers'] += 1
                widths['indexedClass'][cls] += 1
                widths['keywordRole'][role] += 1
                widths['listWordCount'][len(local)] += 1
                widths['taggedKeyCount'][len(tagged)] += 1
                widths['nextScopeCount'][scope] += 1
                if len(local)>1:
                    widths['listWordCountByClass'][str(len(local))+'/'+cls] += 1
                if local[0] in (101,102):
                    widths['firstWordAgainstClass'][str(local[0])+'/'+cls] += 1
                verified.add(d)
                fields=[[a,a+10,'headWordsUnknown'],[a+10,a+12,'firstPairMarker'],
                        [a+12,a+14,'firstKeyUnknown'],[a+14,a+18,'additionalKeyCount']]
                if a+18<q:
                    fields.append([a+18,q,'additionalKeyPairs'])
                fields += [[q,q+2,'beforeWordCountUnknown'],[q+2,r,'localListCount'],
                           [r,tail,'localListWords'],[tail,tail+4,'wordThreeUnknown'],
                           [tail+4,stop,'scopeCount']]
                if scope==0:
                    fields += [[stop,stop+8,'beforeChooserUnknown'],
                               [stop+8,end,'bodyChooserDeclaration']]
                else:
                    fields += [[stop,stop+2,'scopeMarkerUnknown'],
                               [stop+2,end,'solidBodyReferenceDeclaration']]
                assert all(z==p for (_,z,_),(p,_,_) in zip(fields,fields[1:]))
                rows.append([d,i,fields])
    rows.sort(key=lambda v:(v[0],v[1],v[2][0][0]))
    raw=(json.dumps(rows,separators=(',',':'))+'\n').encode()
    if out:
        out.write_bytes(lzma.compress(raw))
    stats['verifiedFiles']=len(verified)
    print(json.dumps(dict(counts=stats,byRelease=by_code,fields=widths,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for k in ('root','maps'):
        ap.add_argument(k,type=Path)
    ap.add_argument('--out',type=Path)
    a=ap.parse_args()
    main(a.root,a.maps,a.out)
