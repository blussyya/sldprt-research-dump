"""Locate typed parallel lengths and check the feature that contains each value."""
from bisect import bisect_left
from collections import Counter,defaultdict
import json,math,re,struct,sys
from pathlib import Path
BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}')for n in (183,195,458,616)]
from arrays import inputs
from named_scalars import generic
from parameters import CONFIG,NUMBER,candidates,database,features_tag,keyword
from radius_dimension_records import active

def tag(name):
    return struct.pack('<3H',65535,1,len(name))+name.encode()
MARK=tag('ParallelPlaneDistanceDim_c')
HANDLE=tag('moFeatureDimHandle_c')
LENGTH=tag('moLengthParameter_c')
BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)
FORM=struct.Struct('<IHH')
RAW=struct.Struct('<d')
SHIFTS=(-4,-2,2,4)
def main(root,maps):
    counters=defaultdict(Counter)
    widths=Counter();records=[];rejected=[]
    for f in inputs(root,maps):
        h=f['sha'][:8];c=f['version'];r=counters[c]
        by={s['type']:s for s in f['streams']}
        kw=by.get('KeyWords',by.get('KeyWords__ZLB'))
        if kw is None:continue
        try:features,text=keyword(kw)
        except BAD:continue
        cfg=active(by.get('CMgrHdr2'),c)
        pmi=defaultdict(set)
        db=by.get('PMISemanticDataDB')
        if db:
            try:
                for item in database(db,Counter())[0].values():
                    v=item.get(b'dimItems',[])
                    if len(v)!=1 or b'cadText' not in item or b'value' not in v[0]:continue
                    q=v[0]; t=q.get(b'dimSubType', b'').decode('utf-8')
                    pmi[item[b'cadText'].decode('utf-8')].add((t,float(q[b'value'])))
            except BAD:pmi.clear()
        for s in f['streams']:
            b=s['data'];i=s['id'];m=CONFIG.fullmatch(s['name'])
            if not m or MARK not in b:continue
            try:
                node=features_tag(b)
                F=sorted((a,j,n,features[j,n])for a,_,j,n in candidates(b,node) if(j,n)in features)
                names={p:(z,o,n,t)for p,z,o,n,t in generic(b,node,c)}
            except BAD:continue
            starts=[x[0]for x in F]
            handles=[x.span()for x in re.compile(re.escape(HANDLE)).finditer(b)]
            for x in re.compile(re.escape(MARK)).finditer(b):
                a,k=x.span();j=bisect_left(starts,a)-1
                r['literal']+=1
                if k+8>len(b):continue
                mode,ptag,ntag=FORM.unpack_from(b,k)
                if not 0x8000<ptag<0xffff or ntag!=node or k+6 not in names:
                    p=k+4+len(LENGTH)
                    if b[k+4:p]==LENGTH and p in names:
                        r['literalNested']+=1
                        npos=p
                        kind='literal'
                    else:
                        r['noNamedBoundary']+=1
                        rejected.append([h,i,c,a,'noNamedBoundary'])
                        continue
                else:
                    npos=k+6
                    kind='short'
                z,_,n,t=names[npos]
                o=z+(14 if c<6000 else 18 if c<10000 else 22)
                if c<10000 and b[z+12:o]!=bytes(o-z-12):
                    r['oldScalarPrefixNotZero']+=1
                    rejected.append([h,i,c,a,'oldScalarPrefixNotZero'])
                    continue
                v=RAW.unpack_from(b,o)[0]
                if not math.isfinite(v) or not 0<v<100:
                    r['nonpositiveOrUnbounded']+=1
                    rejected.append([h,i,c,a,'nonpositiveOrUnbounded'])
                    continue
                if mode not in (1,2):
                    r['otherMode']+=1
                    rejected.append([h,i,c,a,'otherMode'])
                    continue
                r['namedValue']+=1
                r['nested:'+kind]+=1
                r['negative']+=v<0
                r['mode:'+str(mode)]+=1
                r['shiftedNamedBoundary']+=sum(k+d+6 in names for d in SHIFTS)
                fromHandle=[(a0,k0) for a0,k0 in handles if (j<0 or a0>starts[j]) and k0<=a and a-k0<=250]
                tagWidth=None
                if len(fromHandle)==1:
                    q0,y=fromHandle[0]
                    width=a-y
                    tagWidth=[q0,y,width]
                    widths[c,width]+=1
                    expected=(63 if c<5000 else 67 if c<11000 else 91 if c<12000 else
                              99 if c<13000 else 103 if c<17000 else 107)
                    r['wrongHandleWidth']+=width!=expected
                    r['shiftedHandleEnd']+=sum(b[a+d:a+d+len(MARK)]==MARK for d in SHIFTS)
                    if width!=expected:tagWidth=None
                exact=[];labels=[]; close=[]; shifted=0; owner=None;group=None
                if j>=0:
                    owner, name, group=F[j][1:]
                    key=n+'@'+name
                    for tt, y in pmi.get(key,()) if int(m[1])==cfg else ():
                        if y==0 or not math.isfinite(y):continue
                        labels.append(tt)
                        if v==y:exact.append(tt)
                        elif abs(v-y)<=1e-9:close.append(tt)
                        shifted+=sum(RAW.unpack_from(b,o+d)[0]==y for d in SHIFTS)
                    for word in text.get(key,()):
                        mark,number,angle=NUMBER.fullmatch(word).groups()
                        if mark or angle:continue
                        number=number.replace(',','.')
                        digits=len(number.partition('.')[2])
                        y=float(number)
                        if abs(y)>1e-12 and any(abs(y*scale-v)<=(.5*10**(-digits)+1e-10)*scale
                            for scale in (.001,.0254,.01,1.)):
                            r['roundedKeyword']+=1;break
                if labels:r['indexedPMI']+=1
                if exact:r['exactPMI']+=1
                if close:r['nearPMI']+=1
                r['pmiShifted']+=shifted
                records.append([h,i,c,a,k,z,o,mode,owner,group,t,tagWidth,sorted(set(labels)),sorted(set(exact)),sorted(set(close)),kind,npos])
    print(json.dumps(dict(counts=sum(counters.values(),Counter()),versions=counters,
        handleWidths=[[*k,v]for k,v in sorted(widths.items())],rejected=sorted(rejected),rows=sorted(records)),indent=1,sort_keys=True))
if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
