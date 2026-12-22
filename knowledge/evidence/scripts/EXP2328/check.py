from base64 import b64decode
from collections import Counter,defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys
from xml.etree import ElementTree as ET

S,P=map(Path,sys.argv[1:])
sys.path.insert(0,str(S/'EXP203'))
from feature_nodes import body,candidates,clock,features_tag

prior=json.loads(P.read_text())['rows']
keys={(r['h'],a['frame'][0]):(r,a) for r in prior for a in r['archive']
      if a['verdict']=='modifierMismatch' or r['h'].startswith('a4ecc6f5')}
nodes=defaultdict(dict)
for h,i,a,z,*v in json.load(gzip.open(S/'EXP203/ranges.json.gz')):
    nodes[h,i][a,z,v[4]]=v[:4]+v[5:6]

def cls(b,a):
    for n in range(3,90):
        p=a-n-6
        if p>=0 and b[p:p+6]==b'\xff\xff\x01\x00'+struct.pack('<H',n):
            q=b[p+6:a]
            if re.fullmatch(rb'[A-Za-z_][A-Za-z_0-9]*_c',q):
                return q.decode('ascii')
    return None

def names_at(raw,u,names):
    out=[]
    for m in re.finditer(rb'\xff\xfe\xff',raw):
        a=m.start()
        if a+4>len(raw):continue
        z=a+4+2*raw[a+3]
        if len(raw)-z not in (10,18):continue
        try:
            t=raw[a+4:z].decode('utf-16le')
        except UnicodeError:
            continue
        d=(t,t[:-2]) if t.endswith('_0') else (t,)
        if t and t in names:d=(t,)
        for x in d:
            if x and x in names:
                out.append([u+a,u+z,len(raw)-z,x,t!=x])
    return out

results=[]; seen=set(); allrf={}; times={}
for r in json.load(sys.stdin):
    h=r['h']; out=[]
    raw=b64decode(r['keyword']); assert b'<!DOCTYPE' not in raw.upper()
    kw=ET.fromstring(raw if raw.startswith(b'<') else raw[1:])
    assert kw.tag=='Keywords'
    index=defaultdict(set)
    for e in kw.iter():
        i=e.get('id'); name=e.get('Name')
        if i and i.isascii() and i.isdecimal() and name:index[int(i),name].add(e.get('Type') or e.tag)
    RF={}
    for i,(cfg,b) in r['rf']:
        assert cfg==0
        bb=b64decode(b); allrf[h]=bb
        F={(a,z,k):name for a,z,k,name in candidates(bb,features_tag(bb))}
        RF[i]=(bb,F)
    assert len(RF)==1
    for f in r['frames']:
        k=h,f['at']; assert k not in seen; seen.add(k)
        parent,a=keys[k]
        assert f['config']==f['rfCfg']==parent['cfg']==0
        assert f['expandedDigest']==a['frame'][2] and f['localDigest']==parent['localDigest']
        M={name:(v,p) for name,v,p in f['attr']}
        assert len(M)==3
        mod,ms=M['LAST_BODY_MODIFYING_FEATURE_ID']
        assert mod==a['modifier'] and f['member']==a['member']==M['BODY_IN_LIGHTWEIGHT_PERM'][0]==1
        assert M['ATOM_ID_2001'][0]==a['atom']
        i,p,z,n,_=f['feature']; b,F=RF[i]; name=F[p,z,n]
        u,local=f['entryPrefix']; local=b64decode(local); assert u+len(local)==f['at']
        hits=names_at(local,u,set(F.values()))
        assert len(hits)==1 and hits[0][3]==name
        assert sum(v==name for v in F.values())==1
        assert a['ownLists'][0][0]==[n]
        parsed,err=body(b,z,len(b),f['code'])
        assert not err and parsed==nodes[h,i][p,z,n]
        tail=parsed[2]+46
        tick=clock(b,tail)
        state='zeroWord' if b[tail:tail+8]==bytes(8) else 'boundedTime' if 700000000<=tick<=2200000000 else 'outOfCheckedRange'
        face=f['nativeFaceClocks']
        times[h,n]=(tick,face)
        clock_shift={str(d):sum(x[3]==n and x[4]==clock(b,tail+d) for x in face) for d in (-4,-2,2,4)}
        assert not any(clock_shift.values())
        byid=[x[4] for x in face if x[3]==n]
        faceClockState=dict(named=len(face),sameFeature=len(byid),sameFeatureAndSecond=byid.count(tick) if state=='boundedTime' else 0)
        role=['Surface-Imported'] if mod==-1 else ['Imported']
        assert sorted(index[n,name])==role
        Sft={str(d):struct.unpack_from('<I',b,z-4+d)[0]==n for d in (-4,-2,2,4)}
        assert not any(Sft.values())
        out.append(dict(atom=a['atom'],feature=n,modifier=mod,member=1,
                        modifierRawSpan=[ms,ms+4],frame=a['frame'],entry=hits[0][:3],
                        comparedAfterSuffixTrim=hits[0][4],rfSlot=i,rfDigest=sha256(b).hexdigest(),
                        rfNode=[p,z,parsed[3]],clockState=state,clockSpan=[tail,tail+8],
                        literalClass=cls(b,p),keywordsRole=role,shift=Sft,nativeFaceClock=faceClockState,shiftedNativeClock=clock_shift))
    results.append(dict(h=h,cfg=0,rows=out))
assert seen==keys.keys()
for p in results:
    for ix,r in enumerate(p['rows']):
        p0,z0,_=r['rfNode']; current=allrf[p['h']][p0:z0]
        r['neighborSameId']=sum(p['rows'][j]['feature']==r['feature'] for j in (ix-1,ix+1) if 0<=j<len(p['rows']))
        _,face=times[p['h'],r['feature']]
        r['otherFileExactFeatureAndSecond']=sum(
            k==r['feature'] and any(f[3]==k and f[4]==t for f in face)
            for (rh,k),(t,_) in times.items() if rh!=p['h'])
        r['neighborSecondOnly']=sum(
            any(f[4]==times[p['h'],p['rows'][j]['feature']][0] for f in face)
            for j in (ix-1,ix+1) if 0<=j<len(p['rows']))
        r['otherFileSameIdRole']=sum(t['feature']==r['feature'] and t['keywordsRole']==r['keywordsRole']
             for p2 in results if p2 is not p for t in p2['rows'])
        r['otherFileExactRfNodeLead']=sum(allrf[p2['h']][t['rfNode'][0]:t['rfNode'][1]]==current
             for p2 in results if p2 is not p for t in p2['rows'])
print(json.dumps(dict(rows=results),sort_keys=True,separators=(',',':')))
