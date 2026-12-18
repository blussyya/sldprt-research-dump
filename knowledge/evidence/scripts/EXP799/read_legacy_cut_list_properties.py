"""EXP-799. Read the counted legacy cut-list property cache."""
from collections import Counter
import json
import struct
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/'EXP225'),str(BASE/'EXP191')]
from manager import string
from placements import inputs

WIDE=bytes.fromhex('fffeff')


def words(b,p,n):
    return struct.unpack_from(f'<{n}I',b,p)


def read(b,start,count):
    p=start
    out=[]
    fields=[]
    def text(a,label):
        assert b.startswith(WIDE,a)
        q,t=string(b,a)
        assert len(t)<=255 and '\0' not in t
        fields.append((a,q,label))
        return q,t
    for j in range(count):
        p,name=text(p,'cutListProperty.name')
        p,typ=text(p,'cutListProperty.displayType')
        assert name and typ=='Texte'
        p,expr=text(p,'cutListProperty.expression')
        form,zero=words(b,p,2)
        assert form in (0,1) and zero==0
        assert (form==0)==expr.startswith('"SW-')
        if form==0:
            assert '@' in expr and expr.endswith('"')
        fields.extend([(p,p+4,'cutListProperty.expressionForm'),
                       (p+4,p+8,'cutListProperty.expressionTrailerUnknown')])
        q=p+8
        p,cached=text(q,'cutListProperty.cachedText')
        tag,present,reserved=words(b,p,3)
        assert tag==1 and present==int(bool(cached)) and reserved==0
        fields.extend([(p,p+4,'cutListProperty.cachedTagUnknown'),
                       (p+4,p+8,'cutListProperty.cachedPresence'),
                       (p+8,p+12,'cutListProperty.cachedTrailerUnknown')])
        out.append((name,expr,form,q,cached))
        p+=12
    return p,out,fields


def make_numeric(archive,prefix):
    _,expr,form,q,cached=next(x for x in archive if x[1].startswith(prefix))
    assert form==0 and cached
    return q,float(cached)


def main(root,maps,dest):
    f=next(f for f in inputs(root,maps) if f['sha'][:8]=='300f9732')
    d=f['sha'][:8]
    counts=Counter()
    out=[]
    fields=[]
    baseline=None
    for rf in (24,38):
        s=next(q for q in f['streams'] if q['id']==rf and q['type']=='Config-N-ResolvedFeatures')
        b=s['data']
        p=2939
        n,=words(b,p,1)
        assert n==16
        end,rows,spans=read(b,p+4,n)
        assert end==6913 and end<6960
        assert b[end+8:6956]==bytes(35)
        if baseline is None:
            baseline=b[p:end]
        else:
            assert baseline==b[p:end]
        counts['properties']+=len(rows)
        counts['sourceExpressions']+=sum(x[2]==0 for x in rows)
        counts['directLiterals']+=sum(x[2]==1 for x in rows)
        counts['emptyCaches']+=sum(not x[4] for x in rows)
        for start,z in ((p+6,n),(p+4,n-1),(p+4,n+1)):
            try:
                stop,_,_=read(b,start,z)
            except (AssertionError,IndexError,ValueError,UnicodeError,struct.error):
                counts['controlMisses']+=1
            else:
                assert stop!=end
                counts['controlMisses']+=1
        depth,=struct.unpack_from('<d',b,61394)
        radius,=struct.unpack_from('<d',b,30954)
        tpl=json.loads((BASE/'EXP786'/'verified-sheet-template.json').read_text())
        t,=[x for x in tpl['rows'] if x['rf']==rf]
        cn=next(x['data'] for x in f['streams'] if x['name']==s['name'].replace('-ResolvedFeatures',''))
        thick_at=t['dimensions'][3][6]
        thickness,=struct.unpack_from('<d',cn,thick_at)
        assert thickness==t['dimensions'][3][-1]
        val=[
            ('length',*make_numeric(rows,'"SW-Longueur du flanc'),depth),
            ('thickness',*make_numeric(rows,'"SW-Epaisseur de tôlerie'),thickness),
            ('radius',*make_numeric(rows,'"SW-Rayon de pliage'),radius),
        ]
        for role,at,cache,prior in val:
            assert struct.pack('<d',cache)==struct.pack('<d',prior)
            assert abs(cache-(prior+1e-6))>0
            counts['numericalCrossChecks']+=1
        arcs={}
        for _,expr,kind,_,cache in rows:
            if expr.startswith('"SW-Zone de pliage'):
                arcs['bendAllowanceCache']=float(cache)
            if expr.startswith('"SW-Plis'):
                arcs['bendCountCache']=int(cache)
        assert arcs==dict(bendAllowanceCache=.5,bendCountCache=6)
        add=lambda a,z,k:fields.append([d,rf,a,z,k])
        add(p,p+4,'cutListProperty.count')
        for a,z,k in spans:
            add(a,z,k)
        out.append([rf,p,end,[(role,at,cache) for role,at,cache,_ in val],arcs])
    assert counts['properties']==32 and counts['sourceExpressions']==30 and counts['controlMisses']==6
    dest.write_text(json.dumps(dict(id=d,save=7000,counts=counts,rows=out,fields=sorted(fields)),
                               indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
