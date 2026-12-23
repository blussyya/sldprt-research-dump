import base64,hashlib,json,sys,struct,collections,math
from pathlib import Path
from xml.etree import ElementTree as ET
S=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(S/'EXP550'))
from dimension_style_tails import REL,ENV,fonts,units_start,string,UNIT
sys.path.insert(0,str(S/'EXP1197'))
from read_drafting_unit_labels import parse as parse_exclusion, first_font
W={(h,i):r for h,i,r in json.loads(Path(sys.argv[2]).read_text())['rows']}
stats=collections.Counter()
rows=[]
for line in sys.stdin:
    h,c,rr=json.loads(line)
    units={}
    for _,name,enc in rr:
        if not name.lower().endswith('isolidworksinformation.xml'):continue
        xml=ET.fromstring(base64.b64decode(enc))
        for key in ('SW_UnitsLinear','SW_UnitsAngular'):
            exact=[n for n in xml.iter() if n.get('name')==key and len(n)==1 and n[0].tag=='{http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes}i4']
            if len(exact)==1:units[key]=int(exact[0][0].text)
    for i,name,enc in rr:
        if (h,i) not in W:continue
        r=W.pop((h,i));b=base64.b64decode(enc);assert hashlib.sha256(b).hexdigest()==r['digest'] and c==r['c']
        a,z=r['end'],r['z'];w=z-a
        stats['windows']+=1
        assert r['start']<a<z and string(b,r['start'],z)[0]==a
        lo=b.find(REL);hi=b.find(ENV,lo+len(REL))
        assert 0<=lo<z<hi
        f0=first_font(b,lo+len(REL),hi)
        excl=parse_exclusion(b,lo,f0,z+12)
        assert excl is not None
        sentinel=struct.pack('<III',2,3,4)
        q=b[a:z]
        fixed=q[34:46]==sentinel and q[70:82]==sentinel
        if not fixed:stats['wordShapeRefused']+=1;continue
        t0=struct.unpack_from('<3d',q,46);t1=struct.unpack_from('<3d',q,82)
        if not all(math.isfinite(v) and v>0 for v in t0+t1):stats['nonfiniteOrNonpositive']+=1;continue
        stats['fullTripleShape']+=1
        # Read separately framed inline-unit rows before fonts and keep all recorded angle sites.
        lo=b.find(REL);hi=b.find(ENV,lo+len(REL))
        anchors=set()
        if 0<=lo<hi:
            for f,_ in fonts(b,lo+len(REL),hi,68 if c>=17000 else 64):
                u=units_start(b,f,50 if c<8000 else 64)
                if u is None:continue
                while u<f:
                    a0=UNIT.unpack_from(b,u)[-1]
                    if a0==.78539816339745:anchors.add(u+24)
                    u+=(50 if c<8000 else 64)+2
        stats['typedInlineAngle']+=bool(anchors)
        ang=struct.unpack_from('<d',b,min(anchors))[0] if anchors else None
        checks=[struct.pack('<d',v*1000*(4*ang)/180)==q[82+8*j:90+8*j]for j,v in enumerate(t0)] if ang is not None else []
        stats['exactAllThree']+=bool(checks and all(checks))
        stats['exactIndividuals']+=sum(checks)
        stats['zeroExactIndividuals']+=bool(checks and not any(checks))
        s0=189 if w==229 else 205
        cs=[(a+s0,a+s0+4),(a+s0+8,a+s0+12)]
        ok=all(b[x:y]==bytes.fromhex('fffeff00') and string(b,x,y)==(y,'')for x,y in cs)
        stats['twoEmptyCString']+=ok
        ctrl=sum(q[34+d:46+d]==sentinel and q[70+d:82+d]==sentinel for d in(-4,-2,2,4))
        stats['shiftedTripleWords']+=ctrl
        if ang is not None:
            def predicted(vals,angle,factor=1000,denom=180):
                return struct.pack('<3d',*(v*factor*(4*angle)/denom for v in vals))
            stats['fullPiControl']+=predicted(t0,math.pi/4)==q[82:106]
            stats['halfFactorControl']+=predicted(t0,ang,500)==q[82:106]
            for d in (-4,-2,2,4):
                v=struct.unpack_from('<3d',q,46+d)
                if all(math.isfinite(x)for x in v):
                    stats['shiftedFirstTriple']+=predicted(v,ang)==q[82:106]
                stats['shiftedSecondTriple']+=predicted(t0,ang)==q[82+d:106+d]
                alt=struct.unpack_from('<d',b,min(anchors)+d)[0]
                if math.isfinite(alt):stats['shiftedInlineAngle']+=predicted(t0,alt)==q[82:106]
        stats['shiftedEmptyCString']+=sum(string(b,x+d,z)==(y+d,'')for x,y in cs for d in (-4,-2,2,4))
        pair=[]
        if w in (257,261) and ang is not None:
            u=struct.unpack_from('<d',q,110)[0]
            target=q[118:126]
            pair=[struct.pack('<d',u*1000*(4*ang)/180)==target]
            stats['modernPair']+=1
            stats['modernPairExact']+=pair[0]
            stats['shiftedFirstPair']+=sum(struct.pack('<d',struct.unpack_from('<d',q,110+d)[0]*1000*(4*ang)/180)==target for d in(-4,-2,2,4))
            stats['shiftedSecondPair']+=sum(struct.pack('<d',u*1000*(4*ang)/180)==q[118+d:126+d] for d in(-4,-2,2,4))
            stats['fullPiPairControl']+=struct.pack('<d',u*1000*math.pi/180)==target
            stats['halfFactorPairControl']+=struct.pack('<d',u*500*(4*ang)/180)==target
        lc=units.get('SW_UnitsLinear');ac=units.get('SW_UnitsAngular')
        stats['xml:'+str(lc)+':'+str(ac)+':'+str(all(checks))]+=1
        rows.append([h,i,c,a,z,r['digest'],[min(anchors),len(anchors)] if anchors else [],checks,ok,pair,lc,ac])

assert not W
print(json.dumps(dict(counts=dict(stats),absent=len(W),rows=sorted(rows)),sort_keys=True,separators=(',',':')))
