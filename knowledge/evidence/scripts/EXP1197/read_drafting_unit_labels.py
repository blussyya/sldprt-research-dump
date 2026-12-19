"""Read the counted unit labels before the first drafting font."""
from collections import Counter,defaultdict
import json,re,struct,sys
from pathlib import Path
BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP183'))
from arrays import inputs

def mfc(name):
    return struct.pack('<3H',65535,1,len(name))+name.encode('ascii')

def wide(text):
    return b'\xff\xfe\xff'+bytes([len(text)])+text.encode('utf-16le')

REL=mfc('moRelMgr_c')
ENV=mfc('moEnvFolder_c')
UNITS=mfc('moUnitsTable_c')
LENGTH=mfc('moLengthUserUnits_c')
FORM=[('m',),('mm',),('cm',),('km',),('um',),('µm','μm','мкм'),('nm',),('s',),('Hz',),('Pa',)]
ANCHOR=wide('m')+wide('mm')+wide('cm')
WIDE=bytes.fromhex('fffeff')
FONT_TAIL=struct.pack('<4d',1,0,0,1)

def atom(b,p,z):
    if p+4>z or b[p:p+3]!=WIDE or not 0<b[p+3]<255:
        return None
    e=p+4+2*b[p+3]
    if e>z: return None
    try: t=b[p+4:e].decode('utf-16le')
    except UnicodeDecodeError: return None
    if not t.isprintable():return None
    return e,t

def first_font(b,start,stop):
    for m in re.compile(re.escape(WIDE)).finditer(b,start,stop):
        at=m.start(); r=atom(b,at,stop)
        if not r:continue
        e,_=r
        if e+64>stop or b[e+32:e+64]!=FONT_TAIL:continue
        size=struct.unpack_from('<d',b,e)[0]
        if size==-1 or 1e-7<=size<=1:
            return at

def parse(b,begin,z,at):
    if at-12<begin:return None
    x,y,n=struct.unpack_from('<3I',b,at-12)
    if x!=1 or y!=1 or n not in (10,20):return None
    p=at; offsets=[]; forms=[]
    for j in range(n):
        r=atom(b,p,z)
        if r is None:return None
        e,t=r
        variants=FORM[j%10]
        if t not in variants:
            return None
        forms.append(variants.index(t));offsets.append((p,e))
        p=e
    return p,n,forms,offsets

def main(root,maps):
    counts=Counter(); versions=defaultdict(Counter); shapes=Counter(); units=Counter(); rows=[]; missed=Counter(); unresolved=[]
    for f in inputs(root,maps):
        h=f['sha'][:8]; c=f['version']
        for s in f['streams']:
            if s['type']!='Config-N':continue
            i,b=s['id'],s['data']
            counts['configs']+=1
            if b.count(REL)!=1 or b.count(ENV)!=1:continue
            a=b.index(REL)+len(REL);end=b.index(ENV)
            if end<a:continue
            z=first_font(b,a,end)
            if z is None:continue
            v=versions[c]
            v['managerAndFirstFont']+=1
            hits=[m.start() for m in re.compile(re.escape(ANCHOR)).finditer(b,a,z)]
            accepted=[(p,r) for p in hits if (r:=parse(b,a,z,p))]
            if len(accepted)!=1:
                v['noUniqueList']+=1;missed[c,len(hits),len(accepted)]+=1
                if hits:unresolved.append([h,i,c,a,z,hits,len(accepted)])
                continue
            p,(e,n,forms,offsets)=accepted[0]
            v['read']+=1
            v['twoSets']+=n==20
            v['countShiftPass']+=sum(struct.unpack_from('<I',b,p-4+q)[0] in (10,20) for q in (-4,-2,2,4))
            v['shiftedListPass']+=sum(parse(b,a,z,p+q) is not None for q in (-4,-2,2,4))
            v['extraUnitAnchors']+=len(hits)-(n//10)
            v['differentSpelling']+=any(forms)
            v['unequalLabelSetCopies']+=n==20 and forms[:10]!=forms[10:]
            unit_code=None
            if b[:a].count(UNITS)==1:
                u=b.index(UNITS)+len(UNITS)+2
                if b[u:u+len(LENGTH)]==LENGTH:
                    unit_code=struct.unpack_from('<I',b,u+len(LENGTH))[0]
                    units[n,unit_code]+=1
            shapes[c,z-e,n]+=1
            rows.append([h,i,c,a,p,e,z,n,forms,offsets,unit_code])
    print(json.dumps(dict(counts=counts,versions=versions,shapes=[[*k,v]for k,v in sorted(shapes.items())],
                          unitCodes=[[*k,v] for k,v in sorted(units.items())],
                          missed=[[*k,v]for k,v in sorted(missed.items())],unresolved=unresolved,rows=sorted(rows)),
                     indent=1,sort_keys=True))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
