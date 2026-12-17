"""Match naming-row seconds to the source feature's stored FILETIME."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,195,203,204)]
from arrays import inputs
from child_lists import candidates2
from feature_nodes import candidates, clock, features_tag
from names import pair_tag
from parameters import keyword


def times(st,code,keys):
    result=defaultdict(set)
    b=st['data']
    try:
        tag=(features_tag(b) if st['type']=='Config-N-ResolvedFeatures' else pair_tag(b))
    except (AssertionError,ValueError,struct.error):
        return result
    nodes=list(candidates(b,tag))
    for j,(_,z,ident,name) in enumerate(nodes):
        if (ident,name) not in keys:
            continue
        stop=nodes[j+1][0] if j+1<len(nodes) else len(b)
        try:
            options=list(candidates2(b,z,stop,code))
            if len(options)!=1:
                continue
            sec=clock(b,options[0][3]+46)
        except (AssertionError, IndexError, UnicodeError,ValueError,struct.error):
            continue
        if sec>0:
            result[ident].add(sec)
    return result


def main(root,maps):
    groups=defaultdict(list)
    for row in json.loads((BASE/'EXP465/counts.json').read_text())['ranges']:
        groups[row[0]].append(row)
    counts=Counter()
    by_code=defaultdict(Counter)
    result=[]
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        if d not in groups:
            continue
        ss=f['streams']
        by_id={s['id']:s for s in ss}
        key=next((s for s in ss if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        keys,_=keyword(key) if key else ({},{})
        config={s['name'].casefold():s['id'] for s in ss if s['type']=='Config-N'}
        clocks={s['id']:times(s,code,keys) for s in ss if s['type'] in
                ('Config-N','Config-N-ResolvedFeatures')}
        for _,_,i,a,z,n,_,c_copy,v_copy,same in groups.pop(d):
            st=by_id[i]
            b=st['data']
            ident,second=struct.unpack_from('<II',b,a+10)
            j=config.get(st['name'].casefold().removesuffix('-resolvedfeatures'))
            left=clocks[i]
            right=clocks.get(j,{})
            scope=left.get(ident,set())|right.get(ident,set())
            alternate=left.get(ident+1,set())|right.get(ident+1,set())
            same_time=second in scope
            copy_check=same and c_copy and v_copy and c_copy[0]>0 and v_copy[0]>0
            c=Counter(lists=1,rows=n,listsWithTime=bool(scope),
                      rowsWithTime=n*bool(scope),listsMatch=same_time,
                      rowsMatch=n*same_time,secondPlusOne=second+1 in scope,
                      secondMinusOne=second-1 in scope,nextID=second in alternate,
                      matchInConfig=second in right.get(ident,set()),
                      matchInFeatures=second in left.get(ident,set()),
                      uniqueComparisons=len(scope)==1,
                      knownCopyAndTime=copy_check and same_time,
                      knownCopyAndTimeRows=n*(copy_check and same_time))
            counts.update(c)
            by_code[code].update(c)
            result.append([d,code,i,a,z,n,bool(scope),same_time,copy_check,
                           second in right.get(ident,set()),second in left.get(ident,set())])
    assert not groups
    return dict(counts=counts,bySaveCode=by_code,ranges=sorted(result))


if __name__=='__main__':
    print(json.dumps(main(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
