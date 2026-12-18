"""EXP-785. Compare legacy sketch leaders and display values with the counted geometry."""
from collections import Counter
import json
import math
import struct
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE/'EXP784'))
from verify_legacy_sketch import arrays, f64, inputs, planes, transpose, u16, u32

AT = (17744, *range(17800, 18648, 106))
PARAMETERS = ('d7','d9','r3','d12','d14','d28','d30','d32','d34')
TYPES = ('5','6','6','9','12','25','26','9','9')


def main(root,maps,replay,dest):
    runs = {r['name']:r for r in json.loads(replay.read_text())['rows']}
    prior = {r['stream']:r for r in json.loads(
        (BASE/'EXP784'/'verified-sketch-owners.json').read_text())['rows']}
    fields, result, seen = [], [], set()
    counts = Counter()
    for part in inputs(root,maps):
        d = part['sha'][:8]
        if d!='300f9732' or d in seen:
            continue
        seen.add(d)
        streams = {q['name'].split('/')[-1]:q for q in part['streams']}
        for cfg, r in sorted(runs.items()):
            s = streams[cfg+'-ResolvedFeatures']
            b = s['data']
            mark = lambda a,z,k:fields.append([d,s['id'],a,z,k])
            p = prior[s['id']]
            start,end,feature,body,z,ob,plane_a,plane_z,plane_id,rot,mat,scale,one,two,chains,display,seg = r['firstSketch']
            assert (start,end,feature,body,z,plane_a,plane_z,plane_id,rot,scale)==(
                9992,30105,22,10185,30085,29912,29967,3,1,1)
            assert r['sheetStart']==[end,30288,63]
            ref = planes(streams[cfg+'-LWDATA'],7000)[plane_id]
            assert ref[2]==tuple(x for row in mat for x in row)
            assert b[plane_z+7:plane_z+79]==f64(*ref[2])!=f64(*transpose(ref[2]))
            mark(plane_z+7,plane_z+79,'legacy.profileReferencePlaneMatrix')
            t = r['indicators']
            assert len(t)==u32(b,29704)==2 and [x[3:] for x in t]==[[ob,'sgSketch',1],[ob,'sgSketch',0]]
            mark(29704,29708,'legacy.extensionLineCount')
            for a,e,k,refid,kind,flag in t:
                assert u16(b,e-4)==ob and u16(b,e-2)==flag and u16(b,e-6)!=ob
                mark(e-4,e-2,'legacy.extensionLineSketchRef')
                mark(e-2,e,'legacy.extensionLineFlag')
            assert len(one)==u16(b,AT[0]-2)==1 and len(two)==u16(b,AT[1]-2)==8
            assert tuple(str(q[0]) for q in one+two)==TYPES
            _,_,P,L,C,_ = next(q for q in arrays(b,7000) if q[0]==10187)
            xy = [struct.unpack_from('<2d',b,q[3]+2) for q in P]
            assert [q[0] for q in seg]==[u32(b,q[1]) for q in L+C]
            assert [q[1] for q in seg]==[u32(b,q[1]+4) for q in L+C]
            line = seg[:len(L)]
            arc = seg[len(L):]
            assert len(chains)==1
            ca,cz,ps = chains[0]
            assert ps==[3,2,1] and struct.unpack_from('<3I',b,ca+23)==tuple(ps)
            route = [next(q[2:4] for q in seg if q[0]==k) for k in ps]
            assert set(route[0])&set(route[1])=={3} and set(route[1])&set(route[2])=={1}
            assert not (set(route[0])&set(route[2]))
            mark(ca+23,ca+35,'legacy.sketchChainMemberNumbers')
            relation_rows = []
            for k,(a,(role,*H)) in enumerate(zip(AT,one+two)):
                assert role==u32(b,a+26)
                slots = [h[1] for h in H]
                kinds = [h[0] for h in H]
                check = None
                if k==0:
                    u,v=line[slots[0]][2:4]
                    check = abs(xy[u][0]-xy[v][0])
                if k==1:
                    check = float(not(set(line[slots[1]][2:4])&set(arc[slots[0]][2:4])))
                if k==3:
                    check = math.dist(*[xy[i] for i in slots])
                if k==4:
                    u,v=line[slots[0]][2:4]
                    p0=xy[slots[1]]
                    dx,dy = [x-y for x,y in zip(xy[u],xy[v])]
                    check = abs(dx*(p0[1]-xy[v][1])-dy*(p0[0]-xy[v][0]))/math.hypot(dx,dy)
                if k in (5,6):
                    check = abs(xy[slots[0]][k==5]-xy[slots[1]][k==5])
                if k==7:
                    _,_,u,v,c = arc[slots[0]]
                    check = abs(math.dist(xy[slots[1]],xy[c])-math.dist(xy[u],xy[c]))
                if check is not None:
                    assert check==0
                if k==2:
                    assert kinds[-1]=='sgLineHandle' and slots[-1]>=len(L)
                if k==8:
                    assert kinds[-1]=='sgPointHandle' and slots[-1]>=len(P)
                counts['relationGeometryChecks'] += check is not None
                mark(a+26,a+30,'legacy.sketchRelationType')
                for q,h in enumerate(H):
                    off=a+42+12*q
                    assert u16(b,off+2)==h[1]
                    mark(off,off+2,'legacy.sketchRelationHandleClass')
                    mark(off+2,off+4,'legacy.sketchRelationHandleSlot')
                relation_rows.append([a,role,slots,kinds,check])
            checked = {'d'+str(q[0]):q[1] for q in p['geometryMatches']}
            checked['r3'] = next(q[1] for q in p['radiusTests'] if q[0]==3 and q[2]==0)
            assert set(PARAMETERS)<=checked.keys()
            assert len(display)==u16(b,18662)==9
            mark(18660,18664,'legacy.sketchDisplayListHeader')
            loc = []
            for j,(kind,a,e,handle,fav) in enumerate(display):
                key=PARAMETERS[j]
                x=checked[key]
                x2=checked[PARAMETERS[(j+1)%len(PARAMETERS)]]
                k=a+(u16(b,a+4)+6 if u16(b,a)==0xffff else 2)
                assert handle-k==396
                assert b[fav-12:fav-4]==b[x:x+8]
                assert b[fav-14:fav-6]!=b[x:x+8] and b[fav-10:fav-2]!=b[x:x+8]
                assert b[fav-12:fav-4]!=b[x2:x2+8]
                idxs = [u for u in range(a,e-7) if b[u:u+8]==b[x:x+8]]
                assert fav-12 in idxs
                mark(fav-12,fav-4,'legacy.sketchDisplayCheckedF64')
                loc.append([kind,a,e,handle,fav,x,fav-12,idxs])
                counts['display.'+kind] += 1
            result.append(dict(id=d,stream=s['id'],body=ob,placement=[plane_id,plane_z+7,plane_z+79],
                               indicators=t,chain=[ca,cz,ps],relations=relation_rows,displays=loc,stop=r['stop']))
    assert len(result)==2 and counts['relationGeometryChecks']==14
    dest.write_text(json.dumps(dict(counts=counts,fields=sorted(fields),rows=result),indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
