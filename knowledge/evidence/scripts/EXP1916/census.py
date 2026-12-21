"""Census tied row stamps within the same independently framed configuration manager."""
from collections import defaultdict,Counter
from hashlib import sha256
from pathlib import Path
import base64,json,lzma,struct,sys

p=Path(sys.argv[1])
sys.path.insert(0,str(p/'EXP191'))
from manager import headers, manager
old={r['h']:r for r in json.load(lzma.open(p/'EXP1702/proof.json.xz'))['rows']}
get=lambda item:base64.b64decode(item[1],validate=True)
groups=defaultdict(Counter);witness=[];refused=[];seen=set()
for line in sys.stdin:
    q=json.loads(line); h=q['h']; g=q['group']; c=q['code']; C=groups[g]
    assert h not in seen;seen.add(h);C['candidate files']+=1
    why=None
    if q['head'] is None or q['manager'] is None:
        why='missing or nonunique header/manager'
    else:
        hb,mb=get(q['head']),get(q['manager'])
        assert sha256(hb).hexdigest()==q['head'][0] and sha256(mb).hexdigest()==q['manager'][0]
        try:
            hrows,_=headers(hb,3400 if c==3800 else c)
            mrows=manager(mb)
            if c==3800:assert len(hrows)==1 and hrows[0][1]==hrows[0][2]==len(hb)
            hm={r[4]:r[6] for r in hrows}; mm={r[3]:r[4] for r in mrows}
            assert len(hm)==len(hrows)==len(mrows)==len(mm) and hm==mm and hm
        except (AssertionError,ValueError,IndexError,TypeError,struct.error):
            why='unverified complete named roster'
    if why:
        C[why]+=1;refused.append([h,g,c,why]);continue
    C['independently named rows']+=len(hrows)
    C['complete files']+=1
    roll=defaultdict(list)
    known=old.get(h)
    active=[r[4] for r in hrows if r[3]==1]
    if known and known['active']:assert active==[known['active']['id']]
    for _,_,_,flag,n,stamp,*_ in hrows:
        if stamp:roll[stamp].append(n)
        else:C['literal zero stamp rows']+=1
    any_tie=False
    for ids in roll.values():
        if len(ids)<2:continue
        ids=sorted(ids); any_tie=True
        keep=known['active']['id'] if known and known['active'] else None
        same=known is not None and sorted(known['activeCandidateIds'])==ids and keep in ids
        C['collision groups']+=1
        C['groups with previously verified active']+=same
        options=[[i,q['structures'].get(str(i),{'ordinary':0,'local':0})] for i in ids]
        C['groups with two ordinary partition names']+=sum(m['ordinary']==1 for _,m in options)>=2
        witness.append([h,g,c,ids,active,keep,same,options,q['head'][0],q['manager'][0]])
    C['files with collisions']+=any_tie
print(json.dumps(dict(groups=groups,witness=sorted(witness),withheld=sorted(refused)),sort_keys=True,separators=(',',':')))
