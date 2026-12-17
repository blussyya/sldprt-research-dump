from collections import Counter,defaultdict
import json,re,struct,sys
from pathlib import Path

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{x}') for x in (183,191,203)]
from arrays import inputs
from manager import string
from feature_nodes import xml,features_tag,candidates
from names import pair_tag

D=b'\xff\xff\x01\x00\x07\x00moICE_c'
S=b'\xff\xfe\xff'
counts=defaultdict(Counter);observations=[];seen=set()
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
    d,c=f['sha'][:8],f['version']
    if d in seen:continue
    seen.add(d)
    G=counts[c]
    index=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
    ns={(int(n.get('id')),n.get('Name')):n.tag for n in xml(index)
        if n.get('id') and n.get('Name')}
    names=defaultdict(list)
    for (i,name),kind in ns.items():
        names[name].append((i,kind))
    configs={s['name']:s for s in f['streams'] if s['type']=='Config-N'}
    for s in f['streams']:
        if s['type']!='Config-N-ResolvedFeatures':continue
        b=s['data']; i=s['id']
        try:
            ary=[(a,p,q,ns[p,q]) for a,_,p,q in candidates(b,features_tag(b)) if (p,q) in ns]
        except (AssertionError,KeyError,IndexError,ValueError,struct.error,UnicodeError):
            ary=[]
        source=configs.get(s['name'].removesuffix('-ResolvedFeatures'))
        try:
            tag_alt=pair_tag(source['data']) if source else None
            alternate=[(a,p,q,ns[p,q]) for a,_,p,q in candidates(b,tag_alt) if (p,q) in ns] if tag_alt else []
        except (AssertionError,KeyError,IndexError,ValueError,struct.error,UnicodeError):
            tag_alt=None
            alternate=[]
        for hit in re.finditer(re.escape(D),b):
            G['declaration']+=1
            start=hit.end()
            t=struct.unpack_from('<H',b,start)[0]
            if not(0x8000<=t<0xffff and b.startswith(S,start+2)):
                continue
            try:after,name=string(b,start+2)
            except (AssertionError,IndexError,ValueError,struct.error,UnicodeError):continue
            if after+12>len(b):continue
            h0,h1,indexed=struct.unpack_from('<3I',b,after)
            G['wrappedString']+=1
            G['knownName']+=name in names
            G['knownIdAndName']+=(indexed,name) in ns
            G['zeroWord0']+=h0==0
            G['fixedWord1']+=h1==0xc00201ca
            G['shiftedIdAndName']+=sum((struct.unpack_from('<I',b,after+8+k)[0],name) in ns for k in (-2,2))
            exact=[a for a in ary if a[1:3]==(indexed,name)]
            future=[a for a in ary if a[0]>hit.start()]
            earlier=[a for a in ary if a[0]<hit.start()]
            G['knownStreamFeature']+=bool(exact)
            G['sameStartByStreamTag']+=len(exact)==1 and exact[0][0]==start
            via='sameStream' if len(exact)==1 and exact[0][0]==start else None
            if not exact:
                G['missingDirectTag']+=tag_alt is None
                alt=[a for a in alternate if a[1:3]==(indexed,name) and a[0]==start]
                G['altConfigTagResolvesSamePosition']+=bool(alt)
                if alt:
                    via='configurationTag'
                G['altTagFails']+=tag_alt is not None and not alt
                G['hasRawShortTaggedNode']+=t>=0x8000
            G['nextFeature']+=bool(future and exact and min(future)==min(exact))
            G['previousFeature']+=bool(earlier and exact and max(earlier)==max(exact))
            known=[i for i,_ in names.get(name,[])]
            observations.append([d,i,c,hit.start(),start,after,len(name),indexed,h0,h1,
                   ns.get((indexed,name)),[a[0] for a in exact],known,via])
print(json.dumps(dict(byCode=counts,rows=sorted(observations)),indent=2,sort_keys=True))
