"""EXP-851. Check the two saved code-15000 helix parameter sets."""
import json
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP837'))
from read_versioned_split_selections import inputs,tag,candidates,features_tag,xml,broad

D='0d68d32d'


def main():
    f=next(f for f in inputs(*map(Path,sys.argv[1:3])) if f['sha'][:8]==D)
    c=f['version'];s=f['streams'][9];b=s['data']
    assert c==15000 and s['type']=='Config-N-ResolvedFeatures'
    K=next(k for k in f['streams'] if k['type'] in ('KeyWords','KeyWords__ZLB'))
    N={(int(q.get('id')),q.get('Name')):q.get('Type') for q in xml(K) if q.get('id') and q.get('Name')}
    F=[(a,z,j,N[j,t]) for a,z,j,t in candidates(b,features_tag(b)) if (j,t) in N]
    fields=[];rows=[]
    for owner,body,copies,d5,d7,d4,selection in (
        (382,46210,((47252,47276),(48711,),(50371,)),49922,51474,None,0),
        (910,106647,((107519,107543,107689,107713),(109388,109412,109558,109582),(111184,)),110735,112287,108866,1)):
        a,z,_,_=next(x for x in F if x[2:]==(owner,'Helix/Spiral'))
        assert a<body and (a,z)==((40205,40249) if owner==382 else (104631,104675))
        if owner==382:
            h=tag('moHelix_c')
            assert b[a-len(h):a]==h
            fields.append([D,9,a-len(h),a,'helixVariants.literalClass'])
        else:
            assert struct.unpack_from('<H',b,a-2)==(0x8821,)
        v=lambda p:struct.unpack_from('<d',b,p)[0]
        phase,H,P,N,R=[v(body+j) for j in (-16,0,8,16,32)]
        assert struct.unpack_from('<I',b,body-8)==(selection,)
        assert struct.pack('<d',H/P)==b[body+16:body+24]
        assert abs(N*P-H)<=math.ulp(H)
        for j,k,n in [(-16,8,'startAngle'),(0,8,'axialHeight'),(8,8,'pitch'),(16,8,'turns')]:
            fields.append([D,9,body+j,body+j+k,'helixVariants.'+n])
        for offset,rows0,kind in zip((0,8,16),copies,('heightCopy','pitchCopy','turnsCopy')):
            for dest in rows0:
                assert b[dest:dest+8]==b[body+offset:body+offset+8]
                fields.append([D,9,dest,dest+8,'helixVariants.'+kind])
        for d,g,saved in [(d5,'D5',body+16),(d7,'D7',body-16)]+([(d4,'D4',body+8)] if d4 else []):
            text=b'\xff\xfe\xff\x02'+g.encode('utf-16-le')
            assert b[d-30:d-22]==text and b[d:d+8]==b[saved:saved+8]
            fields.append([D,9,d,d+8,'helixVariants.typed'+g])
        rows.append(dict(owner=owner,start=body,phase=phase,height=H,pitch=P,turns=N,
                         adjacentValue=R,selector=selection))
    S,=[x for x in broad(b,c) if x[0]==34257]
    XY=[struct.unpack_from('<2d',b,w[3]+2) for w in S[2]]
    R=[]
    for q in S[3][1]:
        k=struct.unpack_from('<H',b,q[2])[0]
        u,v=struct.unpack_from('<2H',b,q[3])
        assert u==v
        R.append(math.dist(XY[k],XY[u]))
    assert len(R)==3 and all(abs(r-.003175)<1e-15 for r in R)
    assert all(abs(r-rows[0]['adjacentValue'])>.001 for r in R)
    print(json.dumps(dict(file=f['sha'],stream=9,save=c,helices=rows,sourceSketch=380,
                          sourceArcRadii=R,fields=sorted(fields)),separators=(',',':'),sort_keys=True))


if __name__=='__main__':
    main()
