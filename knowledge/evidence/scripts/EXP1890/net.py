from collections import Counter
from pathlib import Path
import json,sys

s=Path(sys.argv[1]).read_text().split('\nframes=',1)[0]
exec(compile(s,sys.argv[1],'exec'))
known={tuple([h,c,slot,row,col]):(offset,models,kind) for h,_,_,_,c,slot,row,col,offset,models,kind in json.load(open(sys.argv[3]))['rows']}
C=Counter(); records=[]
for f in json.load(sys.stdin):
    defs={r['index']:r for r in f['C']}
    for d in f['data']:
        [[name,c,field]]=d['refs']
        assert name=='INTERSECTION' and field=='intersection_data'
        v=defs[c];p=v['chart'];n=p['n'];payload=raw(d['values']);us=nums(payload); xyz=nums(raw(p['position']))
        if d['type']!=4 or len(us)!=4*n:continue
        assert p['parsedXYZMatches'] and p['chartCount']==n and len(xyz)==3*n
        for slot,s in enumerate(v['surfaces']):
            if s['kind'] not in ('PLANE','CYLINDER','CONE'):continue
            for row in range(n):
                P=tuple(map(F,xyz[3*row:3*row+3]))
                state,hyp=hypotheses(P,s,False)
                C[s['kind']+' '+state]+=1
                if state!='admitted':continue
                for role,sg,t,q,formula,u,den in hyp:
                    for col,w in enumerate(us[4*row:4*row+4]):
                        if not isfinite(w) or w==0 or w==-3.14158e13:continue
                        a=cell(w)
                        if not overlaps(q,a):continue
                        label='ordered' if col==2*slot+role else 'wrong'
                        tag='strict' if inside(q,a) else 'overlap'
                        C[s['kind']+' '+label+' '+tag]+=1
                        key=(f['h'],c,slot,row,col)
                        if key in known:
                            off,models,k=known[key]
                            assert off==d['values']['at']+32*row+8*col and k==s['kind']
                            C[s['kind']+' '+label+' '+tag+' prior E1806 word']+=1
                        if tag=='strict':
                            at=32*row+8*col
                            shifts=[at+o for o in (-4,-2,2,4) if 0<=at+o<=len(payload)-8]
                            endian=nums(payload[at:at+8][::-1])[0]
                            C['shift controls']+=len(shifts)
                            C['shift overlaps']+=sum(overlaps(q,cell(unpack_from('>d',payload,j)[0])) for j in shifts)
                            C['endian controls']+=1
                            C['endian overlaps']+=overlaps(q,cell(endian))
                        records.append([*key,role,sg,t,formula,tag,s['kind'],f['streamDigest'],f['expandedDigest']])
print(json.dumps({'counts':C,'comparisons':records},sort_keys=True,separators=(',',':')))
