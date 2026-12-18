"""EXP-786. Check archived sheet size parameters against the first native body."""
from collections import Counter, defaultdict
import json
import math
import struct
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE/'EXP784'))
from verify_legacy_sketch import f64, inputs, u16, u32

BAR = 1e-9


def get_cylinders(same_config):
    rings = [(state, body) for kind,state,ids,bodies in same_config[4] if kind=='main'
             for atom,rows in bodies if atom==101 for body in rows]
    (state,body), = rings
    native = defaultdict(list)
    for face in body[6][3]:
        surface, sense, loops = json.loads(face)
        if surface[0]!=51:
            continue
        data = dict(surface[1:])
        key = tuple(data['pvec']),tuple(data['axis'])
        native[key].append(struct.unpack('<d',bytes.fromhex(data['radius']))[0])
    return state,body[3],sorted(sorted(rows) for rows in native.values())


def main(root,maps,replay,native,dest):
    W = {r['name']:r for r in json.loads(replay.read_text())['rows']}
    B = {r[2]:r for r in json.loads(native.read_text())['rows']}
    seen, fields, proof, counts = set(), [], [], Counter()
    for full in inputs(root,maps):
        d = full['sha'][:8]
        if d!='300f9732' or d in seen:
            continue
        seen.add(d)
        streams = {s['name'].split('/')[-1]:s for s in full['streams']}
        for cfg,r in sorted(W.items()):
            cfg_s,rfs = streams[cfg],streams[cfg+'-ResolvedFeatures']
            b,q = rfs['data'],cfg_s['data']
            mark = lambda a,z,t:fields.append([d,rfs['id'],a,z,t])
            assert (r['sheetStart'],r['templateEnd'])==([30105,30288,63],[37442,37484,63])
            boundary,node,owner,ref_at,ref,sketch = r['flangeSketch']
            assert (boundary,node,owner,ref_at,sketch)==(37484,37506,80,37574,22)
            assert u16(b,ref_at)==ref==r['top'][-2][2] and u16(b,ref_at+2)!=ref
            mark(ref_at,ref_at+2,'legacy.baseFlangeSketchRef')
            state,mod,pairs = get_cylinders(B[cfg])
            assert B[cfg][0:3]==[d,rfs['id'],cfg] and mod==owner
            assert len(pairs)==3 and all(len(x)==2 for x in pairs)
            inside = r['templateFields'][0][5]
            length = r['templateFields'][3]
            slot,cl,thick,meaning,src,src_end = length[6],length[7],*length[9:]
            assert cl=='moLengthParameter_c' and meaning and thick==inside==0.001
            assert u16(b,35240)==slot and r['style'][-1]==slot
            assert u16(b,35238)!=slot and u16(b,35242)!=slot
            assert q[src_end-12:src_end-8]==bytes(4) and q[src_end-8:src_end]==f64(thick)
            assert q[src_end-12:src_end-4]!=f64(thick)
            assert q[src_end:src_end+1]==b'\0'
            fields.append([d,cfg_s['id'],src_end-8,src_end,'legacy.preloadedSheetThickness'])
            mark(35240,35242,'legacy.templateThicknessRef')
            err = [abs((hi-lo)-thick) for lo,hi in pairs]
            assert max(err)<=BAR and all(abs((hi-lo)-(thick+0.000001))>BAR for lo,hi in pairs)
            assert sum(f64(lo)==f64(inside) and f64(hi)==f64(inside+thick) for lo,hi in pairs)==2
            counts['nativeCoaxialPairs']+=len(pairs)
            counts['innerBendExactPairs']+=2
            a,p,e,z,ext = r['templateTable']
            assert (a,p,e,z,ext)==(31843,31856,32056,32061,True)
            assert b[p:p+3]==b'\xff\xfe\xff' and p+4+2*b[p+3]==e
            assert u32(b,e)==1 and b[e+4]==1
            mark(p,e,'legacy.templateBendTablePath')
            radii, display_fields = r['templateFields'],r['templateDisplays']
            assert len(radii)==len(display_fields)==5
            copies = [(-36,-12),(-36,-12),(),(-36,-12),(-258,)]
            assert [x[8] for x in radii]==['D1','D2','D3',None,'D6']
            entries = []
            for i,(dim,display,off) in enumerate(zip(radii,display_fields,copies)):
                kind,a,z,h,fav,views=display
                assert views==0
                tag_width = u16(b,a+4)+6 if u16(b,a)==65535 else 2
                assert h==a+tag_width+392 and h==dim[0]
                val = thick if i==3 else dim[5]
                p=src_end-8 if i==3 else dim[4]-8
                if i!=3:
                    assert b[p:p+8]==f64(val) and b[p-4:p]==bytes(4)
                    mark(p,p+8,'legacy.templateRadiusParameter' if i==0 else 'legacy.templateDeclaredScalar')
                for n in off:
                    k=fav+n
                    assert k!=p and b[k:k+8]==f64(val)
                    assert b[k-2:k+6]!=f64(val) and b[k+2:k+10]!=f64(val)
                    mark(k,k+8,'legacy.templateDisplayValueCopy')
                    counts['displayValueCopies']+=1
                entries.append([kind,a,z,h,fav,dim[2],p,list(off),val])
            proof.append(dict(id=d,rf=rfs['id'],config=cfg_s['id'],template=[30105,37484,63],
                              tableOffsets=[31856,32056],dimensions=entries,thickness=[slot,src,src_end],
                              geometry=dict(atom=101,state=state,owner=mod,pairs=len(pairs),errors=err),
                              flange=r['flangeSketch']))
    assert len(proof)==2 and counts['displayValueCopies']==14
    dest.write_text(json.dumps(dict(counts=counts,rows=proof,fields=sorted(fields)),indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
