"""Compare stage-header words with checked change lists and named configuration stamps."""
from base64 import b64decode
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json, struct, sys

sys.path.insert(0,str(Path(sys.argv[1])/'EXP191'))
from manager import headers, manager

stats=defaultdict(Counter)
section_hashes=[]
misses=defaultdict(list)
codes=defaultdict(set)
files=defaultdict(set)
seen=set()
for line in sys.stdin:
    q=json.loads(line)
    key=(q['h'],q['cfg'],q['j'])
    assert key not in seen
    seen.add(key)
    code=q['code']
    files['all'].add(key[0])
    codes['all'].add(code)
    h,m=q['hb'],q['mb']
    named=[]
    if h and m:
        try:
            hrows,_=headers(b64decode(h,validate=True),3400 if code==3800 else code)
            if code==3800:assert len(hrows)==1 and hrows[0][1]==hrows[0][2]==len(b64decode(h,validate=True))
            mrows=manager(b64decode(m,validate=True))
            names={r[4]:r[6] for r in hrows}
            assert len(names)==len(hrows)==len(mrows) and names=={r[3]:r[4] for r in mrows}
            named=[r[5] for r in hrows if r[4]==q['cfg'] and r[5]]
        except (AssertionError,IndexError,ValueError,TypeError,struct.error):
            pass
    raw=q['stages']
    data=[r for r in raw if r[2]]
    assert data and len(raw)==len(data)+1
    U=stats['all']
    U['sections']+=1
    U['serialized header fourth positive and unique']+=len({r[9] for r in data})==len(data) and all(r[9]>0 for r in data)
    U['root word bounds first final word']+=q['rootWord']>=raw[0][11]
    U['root word equals first final word']+=q['rootWord']==raw[0][11]
    U['sections with named nonzero stamp']+=len(named)==1
    by={r[1]:r for r in raw}
    scope=[]
    for r in data:
        at,i,to,prev,side,back,h0,h1,h2,h3,f,h5,ins,rem,repl,decl,live=r
        group='fork' if f else 'main'
        C=stats[group]
        files[group].add(key[0]);codes[group].add(code)
        C['changes']+=1
        C['first word is zero']+=h0==0
        C['second word is zero']+=h1==0
        C['third word is zero']+=h2==0
        hi,hr=(h0,h1) if f else (h1,h0)
        C['insertions bounded']+=ins<=hi
        C['removals bounded']+=rem<=hr
        C['insertion word equals count']+=ins==hi
        C['removal word equals count']+=rem==hr
        C['both words equal counts']+=ins==hi and rem==hr
        C['insertion wrong-direction word too small']+=ins>hr
        C['removal wrong-direction word too small']+=rem>hi
        C['third word bounded by declared replacements']+=h2<=decl
        C['third word equals declared replacements']+=h2==decl
        C['third word exceeds actual replacements']+=h2>repl
        C['fourth word equals transport stage index']+=h3==i
        C['fourth word equals replay ordinal']+=h3==q['ordinals'][str(i)]
        C['fourth word equals root index']+=h3==q['root']
        C['fourth word compared with own configuration stamp']+=len(named)==1
        C['fourth word equals own configuration stamp']+=named==[h3]
        C['last word bounded by root word']+=h5<=q['rootWord']
        for j,x in enumerate(q['model'] or ()):
            C[f'fourth word compared with nonzero ModelStamps word {j}']+=x!=0
            C[f'fourth word equals ModelStamps word {j}']+=h3==x
        nxt=by[to]
        if not f:
            C['last word descends on successor']+=nxt[11]<h5
            if nxt[11]>=h5:misses['last word direction'].append([*key,i,at,to,nxt[0]])
        if ins>hi or rem>hr:misses['directional counts'].append([*key,i,at])
        if h2>decl:misses['third word vs declaration'].append([*key,i,at])
        if h2>repl:misses['third word vs count'].append([*key,i,at])
        # Compare the replacement bound with wrong header positions.
        for j,v in enumerate((h0,h1,h3,h5)):
            C[f'wrong replacement word {j} below third']+=v<h2
            C[f'wrong replacement word {j} exceeds declaration']+=v>decl
        scope.append([at,i,to,f,ins<=hi,rem<=hr,h2<=decl,h3==i,named==[h3]])
    section_hashes.append([*key,q['partDigest'],q['native'],sha256(json.dumps(scope,separators=(',',':')).encode()).hexdigest()])
result={'files':{k:len(v) for k,v in files.items()},'codes':{k:sorted(v) for k,v in codes.items()},
    'counts':stats,'exceptions':{k:sorted(v) for k,v in misses.items()},
    'sectionProofSHA256':sha256(json.dumps(sorted(section_hashes),separators=(',',':')).encode()).hexdigest()}
print(json.dumps(result,separators=(',',':'),sort_keys=True))
