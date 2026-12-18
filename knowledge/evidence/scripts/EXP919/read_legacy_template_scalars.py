"""EXP-919. Check the longer numeric prefix in the code-7000 sheet-body templates."""
from pathlib import Path
import collections
import json
import struct
import sys

P=Path(__file__).resolve().parents[1]
for n in (183,192,195,906):
    sys.path.insert(0,str(P/f'EXP{n}'))
from parameters import inputs,candidates,features_tag,short,keyword
from read_sheet_body_lists import read as tables


def read(root,maps):
    R={(q['file'],q['stream']):q for q in tables(root,maps)['lists'] if q['save']==7000}
    out=[]
    for f in inputs(root,maps):
        for s in f['streams']:
            r=R.pop((f['sha'],s['id']),None)
            if r is None:
                continue
            b=s['data']
            k=features_tag(b)
            features=list(candidates(b,k))
            fields=list(short(b,k,7000))
            words=keyword(next(v for v in f['streams'] if v['type'].startswith('KeyWords')))[1]
            checked=collections.Counter()
            rows=[]
            for q in r['rows']:
                lo=q['feature']
                end=next(x[0]for x in features if x[0]>lo)
                terms={}
                for a,nend,generic,name in fields:
                    if not lo<a<end or name not in ('D1','D2','D6','D7'):
                        continue
                    assert name not in terms and b[nend+12:generic+4]==bytes(6)
                    correct=generic+4
                    terms[name]=dict(record=a,valueAt=correct,value=struct.unpack_from('<d',b,correct)[0],
                                     shortPrefixValue=struct.unpack_from('<d',b,generic)[0])
                assert {k:x['value']for k,x in terms.items()}=={'D1':.001,'D2':.5,'D6':.5,'D7':.001}
                assert all(x['shortPrefixValue']!=x['value']for x in terms.values())
                feature,=[z[3]for z in features if z[0]==lo]
                for key,label in [('D1','R1'),('D2','0.5'),('D7','1')]:
                    word=words.get(key+'@'+feature)
                    if word:
                        assert word=={label}
                        checked[key]+=1
                rows.append(dict(atom=q['atom'],owner=q['owner'],template=q['template'],terms=terms))
            out.append(dict(file=f['sha'],stream=s['id'],save=f['version'],keywordChecks=checked,rows=rows))
    assert not R and sum(len(x['rows'])for x in out)==20
    return sorted(out,key=lambda x:(x['file'],x['stream']))


if __name__=='__main__':
    print(json.dumps(read(*map(Path,sys.argv[1:])),indent=2))
