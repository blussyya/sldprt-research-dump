"""EXP-632. Check swept-feature headers after transitional node tails."""
import argparse
import hashlib
import json
import lzma
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183,203,204,624,630)]
from arrays import inputs
from child_lists import candidates2
from feature_nodes import body,candidates,features_tag,history,xml
from feature_body_lists import CHOOSER, CLASSES, ERR, header
from literal_feature_classes import TAG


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
        try:
            releases_saved,_ = history(s0['History'])
        except ERR:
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
                    base = None
                if base is not None:
                    continue
                try:
                    old = [row for row in candidates2(b,q,z,code)
                           if tuple(row[-2:]) in releases_saved]
                except ERR:
                    continue
                if len(old)!=1:
                    continue
                node_tail = old[0][4]
                stats['checkedTransitionalNodeTail'] += 1
                offset = 4 if code<10000 else 8 if code==10000 else 12
                a = node_tail+offset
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
