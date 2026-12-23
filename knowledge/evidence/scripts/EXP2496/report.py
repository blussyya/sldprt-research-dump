from collections import Counter,defaultdict
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
from struct import unpack
from math import isfinite
import json,lzma,sys

def stable(x):
    return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def digest(x):
    return sha256(stable(x)).hexdigest()
def f64(w):
    if w is None or w=='c2bc928f996e0000': return None
    x=unpack('>d',bytes.fromhex(w))[0]
    return F.from_float(x) if isfinite(x) else None
def getword(a):
    return f64(a[1]) if a else None
def state(a):
    if a is None:return 'omitted'
    if a[1]=='c2bc928f996e0000':return 'literal null'
    x=getword(a)
    return 'nonfinite' if x is None else 'positive' if x>0 else 'negative' if x<0 else 'zero'
def compare(x,v):
    if v['state']!='bound' or x is None or v['pointXYZ'] is None:return None
    y=v['pointXYZ']
    a,b=[[getword(w) for w in z] for z in (x,y)]
    if None in a+b:return None
    d=sum((p-q)**2 for p,q in zip(a,b,strict=True))
    t=getword(v['word'])
    return {'bits':all(p[1]==q[1] for p,q in zip(x,y,strict=True)),
            'exact':d==0,'precision':state(v['word']),
            'distanceToWord':None if t is None or t<=0 else 'below' if d<t*t else 'equal' if d==t*t else 'above'}
def pointer(c):
    return (c['value'],c['offset'],c['bits'])
def memberclass(a):
    return 'absent' if a is None else str(a[0])
S=Path(sys.argv[1]);raw=json.load(sys.stdin)
base={(r['h'],r['stream'],r['frame']):r for r in json.load(lzma.open(S/'EXP1688/proof.json.xz'))['frames']}
ownership={(r['h'],r['i'],r['j']):r for r in json.load(lzma.open(S/'EXP2464/proof.json.xz'))['frames']}
assert len(base)==len(ownership)==len(raw)==289
C=Counter(); byCode=defaultdict(Counter); byMember=defaultdict(Counter)
frames=[];exceptions=[]; oneSided=[]; oldProbe=defaultdict(list); fileSet=set()
for r in raw:
    k=tuple(r[a] for a in ('h','stream','frame'))
    prior=base.pop(k); p=ownership.pop(k)
    assert all(r[a]==prior[a] for a in ('code','config','offsets','streamDigest','expandedDigest','bytes'))
    assert [r[a] for a in ('code','config','offsets','streamDigest','expandedDigest','body')]==[p[a] for a in ('c','cfg','frame','streamDigest','expandedDigest','owner')]
    assert r['member']==([p['member'],*p['memberSpan']] if p['memberSpan'] else None)
    assert r['body']==p['owner'];m=memberclass(r['member'])
    ct=Counter(r['counts']);ct['frames']+=1; rows=[]
    if r['edges']:ct['frames with null primary']+=1;fileSet.add(r['h'])
    for e in r['edges']:
        assert e['primary']['value']==0
        ct['EDGE precision '+state(e['edgeWord'])]+=1
        ct[e['state']]+=1
        if e['state']!='reciprocal EDGE pair':
            rows.append(e);continue
        assert e['body']==r['body']
        terms=e['terms'];assert len(terms)==2
        assert terms[0]['fin']==terms[1]['other'] and terms[1]['fin']==terms[0]['other']
        assert set(t['sense'][0][1] for t in terms)==set('+-')
        ct['EDGE reciprocal plus/minus']+=1
        trim_count=sum(t['state']=='owned FIN trim' for t in terms)
        ct[f'EDGE {trim_count} owned FIN trims']+=1
        pair=Counter(t['vertex']['state'] for t in terms)
        ct['vertex pair '+str(sorted(pair.items()))]+=1
        q={'edge':e['edge'],'edgeWord':e['edgeWord'],'primary':pointer(e['primary']),'terms':[]}
        if trim_count==1:
            oneSided.append([*k,e['edge'],*[ [t['fin'],t['scope'],pointer(t['curve'])] for t in terms]])
        for i,t in enumerate(terms):
            other=terms[1-i]
            ct['FIN '+t['state']]+=1
            ct['FIN vertex '+t['vertex']['state']]+=1
            v=t['vertex'];w=other['vertex'];vv={a:b for a,b in v.items() if a!='pointXYZ'}
            z={a:b for a,b in t.items() if a not in ('vertex','trimXYZ','interval')}
            z['vertex']=vv
            if t['state']!='owned FIN trim':
                q['terms'].append(z)
                continue
            assert t['scope']=='actual BODY LOOP FACE'
            ct['FACE precision '+state(t['faceWord'])]+=1
            ct['SP original precision '+state(t['originalWord'])]+=1
            ct['SP original pointer '+str(t['original']['value'])]+=1
            ct['SP own host '+str(t['savedHost']['value']==t['host'])]+=1
            ir=t['interval']
            ct['interval '+ir['state']]+=1
            assert ir['actualHostIdentity']==(t['savedHost']['value']==t['host'])
            ct['UV B_CURVE owner '+str(ir['pointers']['uvOwner']['value'])]+=1
            trimOrder=ir.get('trimOrder')
            s=[x[1] if x else None for x in t['sense']]
            ct['sense '+' '.join(str(x) for x in s)+' '+str(trimOrder)]+=1
            ct['dimension '+str(ir.get('dimension'))+', rational '+str(ir.get('rational'))]+=1
            ct['tail slots '+str(ir.get('tailSlots'))]+=1
            ct['degree '+str(ir.get('degree'))]+=1
            ct['saved parameter order '+str(trimOrder)]+=1
            z['interval']=ir
            x=t['trimXYZ']
            if x and len(x)==2:
                tests=[[compare(y,v),compare(y,w)] for y in x]
                z['comparisons']=tests
                z['trimXYZOffsets']=[[a[0] for a in y] if y else None for y in x]
                z['pointOffsets']=[a[0] for a in v['pointXYZ']] if v.get('pointXYZ') else None
                for j,(own,peer) in enumerate(tests):
                    correct,wrong=(peer,own) if j==0 else (own,peer)
                    for name,c in [('reciprocal first',correct),('own first',wrong)]:
                        if c is None:ct[name+' unbound']+=1;continue
                        ct[name+' compared']+=1
                        if c['bits']:ct[name+' bits exact']+=1
                        if c['exact']:ct[name+' real exact']+=1
                        ct[name+' distance '+str(c['distanceToWord'])]+=1
                if all(tests[j][1-j] is not None for j in range(2)):
                    ct['FIN both bound endpoints']+=1
                    ct['FIN reciprocal first exact endpoint count '+str(sum(tests[j][1-j]['bits'] for j in range(2)))]+=1
                oldProbe[(r['h'],r['expandedDigest'],e['edge'],v['vertex'])].append((e,t,w,tests))
            if ir['state'].startswith('outside'):
                domain=tuple(f64(ir['domain'][i]) for i in ('low','high'))
                pars=tuple(f64(a['word']) for a in ir['parameters'])
                a,b=domain
                # This compares literal bounds only; no periodic continuation is evaluated.
                d=max(max(a-x,x-b,F(0)) for x in pars)
                assert d>0
                ct['outside saved span shorter than domain' if abs(pars[1]-pars[0])<b-a else 'outside saved span at least domain']+=1
                exceptions.append({'file':r['h'],'code':r['code'],'config':r['config'],'stream':r['stream'],'frame':r['frame'],
                   'digest':r['expandedDigest'],'membership':m,'edge':e['edge'],'fin':t['fin'],'host':t['host'],'hostType':t['hostType'],
                   'parameters':ir['parameters'],'domain':ir['domain'],'position':ir['position'],'order':trimOrder,
                   'degree':ir['degree'],'outsideWidth':[d.numerator,d.denominator]})
            q['terms'].append(z)
        rows.append(q)
    C.update(ct);byCode[r['code']].update(ct);byMember[m].update(ct)
    frames.append({'h':r['h'],'stream':r['stream'],'frame':r['frame'],'config':r['config'],'code':r['code'],'expandedDigest':r['expandedDigest'],'streamDigest':r['streamDigest'],
                   'body':r['body'],'membership':r['member'],'counts':dict(ct),'redactedRoleDigest':digest(rows)})
assert not base and not ownership
# Earlier merged-reader witnesses are matched by physical source frame, node and field offsets.
p=json.loads((S/'EXP1826/original.json').read_text())['records']
q=[(r['h'],v) for r in json.load(lzma.open(S/'EXP1788/proof.json.xz')) for v in r['finsWithAlternative']]
assert len(p)==len(q)==58
oldSeen=set();oldTerms=[]
for (h,c,d,w,source),(h0,t) in zip(p,q,strict=True):
    assert h==h0 and source=='mapped null primary pointer' and w['edge']['id']==t[0] and w['vertices'][0]['fin']==t[1]
    candidates=oldProbe[h,d,w['edge']['source'],w['vertices'][0]['precision']['source']]
    assert len(candidates)==1
    e,fin,other,tst=candidates[0]
    assert e['edgeWord']==[w['edge']['offset'],w['edge']['bits']]
    for a,v in zip(w['vertices'],[fin['vertex'],other],strict=True):
        k=a['precision'];assert v['vertex']==k['source'] and v['word']==[k['offset'],k['bits']]
    k0=t[-1];assert k0['parameterBits']==[p['offset'] for p in fin['interval']['parameters']]
    for i,x in enumerate(tst):
        for j,kind in enumerate(('finCompare','peerCompare')):
            assert [x[j]['bits'],x[j]['exact']]==[k0[kind][i]['bits'],k0[kind][i]['real']]
    oldSeen.add((h,d,e['edge']))
    oldTerms.append([h,d,e['edge'],fin['fin'],fin['trim']])
assert len(oldSeen)==32
out={'scope':{'frames':len(raw),'files':len({r['h'] for r in raw}),'streams':len({(r['h'],r['stream']) for r in raw}),
             'codes':sorted({r['code'] for r in raw}),'filesWithNullPrimary':len(fileSet)},
     'counts':dict(C),'byCode':{k:dict(v) for k,v in byCode.items()},'byMember':{k:dict(v) for k,v in byMember.items()},
     'priorWitness':{'edges':len(oldSeen),'terms':len(oldTerms),'digest':digest(oldTerms)},'outside':exceptions,'oneSided':oneSided,'frames':frames}
print(json.dumps(out,sort_keys=True,separators=(',',':')))
