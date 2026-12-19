"""Check the modern view list after an independently indexed short feature box."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}')for n in (1243,203)]
from check_display_before_modern_parameter import annotated_views,choices,history_versions,inputs
from feature_nodes import xml

SHIFTS=(-4,-2,2,4)
WIDTHS=(330,334,344,348)


def load(p):
    return json.loads(lzma.decompress(p.read_bytes())if p.suffix=='.xz'else p.read_bytes())


def scopes(kind,scope):
    known=defaultdict(dict)
    for row in load(BASE/f'EXP1078/{kind}-archive.json.xz'):
        for r in row['rows']:
            if r['validFooter'] and r['count']==0:
                known[row['file'][:8],row['stream']][r['at']+52]=r
    allowed=set(map(tuple,load(scope))) if scope else None
    S=defaultdict(list)
    for h,i,c,_,z,*_ in load(BASE/f'EXP1180/{kind}-long-parameter-blocks.json.xz')['rows']:
        for a,r in known.get((h,i),{}).items():
            if z-a in WIDTHS and (allowed is None or (h,i,c,a,z)in allowed):
                S[h,i].append((a,z,c,r))
    if allowed is not None:
        assert len(allowed)==sum(map(len,S.values()))
    return S


def main(root,maps,kind,out,scope=None):
    S=scopes(kind,scope)
    H={h for h,_ in S}
    C=defaultdict(Counter)
    rows=[]
    missed=[]
    for f in inputs(root,maps):
        h,c=f['sha'][:8],f['version']
        if h not in H:
            continue
        g=C[c]
        tags=annotated_views(f)
        raw=next(s['data']for s in f['streams']if s['type']=='History')
        releases={v for v in history_versions(raw)if 0<v<=c}
        kws=next((s for s in f['streams']if s['type']in ('KeyWords','KeyWords__ZLB')),None)
        index={int(v.get('id'))for v in xml(kws)if v.get('Name')and v.get('id')} if kws else set()
        for s in f['streams']:
            i=s['id']
            b=s['data']
            cfg=s['name'].casefold().removesuffix('-resolvedfeatures')
            ids=tags.get(cfg)
            for a,z,code,box in S.pop((h,i),()):
                assert code==c and not any(b[a-4:a])
                g['candidates']+=1
                pick=choices(b,a,z,c,releases)
                if len(pick)!=1:
                    missed.append((h,i,c,a,z,len(pick)))
                    continue
                r,=pick
                g['matched']+=1
                g['shiftedAnchors']+=sum(bool(choices(b,a,z+k,c,releases))for k in SHIFTS)
                verified=[ids is not None and v in ids for v in r['viewIds']]
                g['viewMembersComparable']+=len(verified)if ids is not None else 0
                g['viewMembersExact']+=sum(verified)
                g['otherTablesSameId']+=sum(any(v in q for kk,q in tags.items()if kk!=cfg)for v in r['viewIds'])
                g['shiftedViewIds']+=sum(v+k in ids for v in r['viewIds']for k in (-1,1))if ids is not None else 0
                g['savedPriorRelease']+=r['release']<c
                value,mode=struct.unpack_from('<2H',b,a)
                g['prefixMode'+str(mode)]+=1
                g['indexedFeatureWord']+=value in index
                g['boxOwnerWord']+=bool(box['n'])and value==box['n'][0]
                g['sameWordAtEight']+=struct.unpack_from('<I',b,a+8)[0]==value
                g['firstBoxCenterCopy']+=any(b[a-46:a-22])and b[a-46:a-22]in b[a:r['start']]
                g['firstBoxDiagonalCopy']+=b[a-22:a-14]in b[a:r['start']]
                g['prefixWidth'+str(r['start']-a)]+=1
                rows.append(dict(file=f['sha'],stream=i,code=c,gapStart=a,
                                 viewMatches=verified,viewTableReadable=ids is not None,
                                 prefixMode=mode,beforeWidth=r['start']-a,**r))
    assert not S
    data=dict(counts=sum(C.values(),Counter()),byCode=C,rows=sorted(rows,key=lambda q:(q['file'],q['stream'],q['start'])),missed=sorted(missed))
    out.write_text(json.dumps(data,sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(data['counts'],sort_keys=True))


if __name__=='__main__':
    root,maps=map(Path,sys.argv[1:3])
    main(root,maps,sys.argv[3],Path(sys.argv[4]),Path(sys.argv[5])if len(sys.argv)>5 else None)
