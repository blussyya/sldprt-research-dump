"""Test the hole name against the independently indexed child sketch arrays."""
from collections import Counter,defaultdict
import json,math,re,struct,sys
from pathlib import Path

S=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(S/f'EXP{e}') for e in (183,192,203,225,226,593)]
from arrays import arrays, inputs, u16
from virtual import recover
from feature_nodes import xml,candidates,features_tag
from end_condition_candidates import profile_poses
from placements import planes
from face_poses import FACE,pose as face_pose
ERROR=(AssertionError,IndexError,KeyError,TypeError,ValueError,struct.error)


def main(root,maps,report):
    jobs=defaultdict(list)
    for r in json.loads(report.read_text())['rows']:
        jobs[r[0],r[1]].append(r)
    R=[];C=Counter();D=defaultdict(Counter);E=defaultdict(Counter)
    for f in inputs(root,maps):
        h=f['sha'][:8]
        ws=[(s,jobs.pop((h,s['id']))) for s in f['streams']if (h,s['id'])in jobs]
        if not ws:continue
        code=f['version']
        kw=next(s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB'))
        names={int(e.get('id')):e for e in xml(kw)if e.get('id')and e.get('Name')}
        for s,rows in ws:
            b=s['data'];i=s['id']
            try:
                lw=planes(next(x for x in f['streams'] if x['name']==s['name'].replace('-ResolvedFeatures','-LWDATA')),code)
            except (*ERROR,StopIteration):
                lw={}
            placement_cache={}
            named=[r for r in rows if r[4] in names and names[r[4]].get('DissectableChildren')]
            C['tested']+=len(rows);C['hasIndexedChildren']+=len(named)
            if not named:continue
            try:
                raw=sorted(candidates(b,features_tag(b)))
                idx=defaultdict(list)
                for j,(a,z,k,n)in enumerate(raw):
                    if k in names and n==names[k].get('Name'):
                        idx[k].append((a,z,raw[j+1][0] if j+1<len(raw)else len(b)))
                A=list(arrays(b,code))
                B,_=recover(b,code,A)
                A=sorted(A+[t[0]for t in B],key=lambda row:row[0])
            except ERROR:
                C['sketchReaderFailed']+=len(named);continue
            for r in named:
                c=Counter()
                owner=r[4]; key=r[5][1]
                name_at=r[3]
                children=[int(x)for x in names[owner].get('DissectableChildren').split(',')if x.isdecimal()]
                ch=[]
                for child in children:
                    if child not in names or names[child].tag!='Sketch':continue
                    if len(idx[child])!=1:continue
                    a,z,end=idx[child][0]
                    for p0,p1,points,line,arc,*_ in A:
                        if not a<=p0<p1<=end:continue
                        ch.append((child,p0,len(points),len(line),len(arc)))
                        if key:
                            c['nonzero']+=1
                            c['pointSlotZeroBased']+=0<=key<len(points)
                            c['pointSlotOneBased']+=1<=key<=len(points)
                            c['lineSlotZeroBased']+=0<=key<len(line)
                            c['arcSlotZeroBased']+=0<=key<len(arc)
                            for k in (0,2,4,6):
                                hits=[z for z in points if struct.unpack_from('<I',b,z[1]+k)[0]==key]
                                c['pointPrefixU32Offset'+str(k)]+=len(hits)==1
                            for k in (0,4):
                                hits=[z for z in line+arc if struct.unpack_from('<I',b,z[1]+k)[0]==key]
                                c['segmentPrefixU32Offset'+str(k)]+=len(hits)==1
                        array_key=(child,p0)
                        if array_key not in placement_cache:
                            transforms={}
                            if lw:
                                for at,_,reference,_ in profile_poses(b,a,end,code,lw,Counter(),0):
                                    o,n,M,_=lw[reference]
                                    transforms[tuple(o)+tuple(n)+tuple(M)]=('datum',at,o,n,M)
                            literals=[a+m.end()for m in re.finditer(re.escape(FACE),b[a:end])]
                            short=[p for p in range(p1+2,end-114)
                                   if 0x8000<=u16(b,p-2)<65535 and b[p+48]<=1]
                            for p in sorted(set(literals+short)):
                                try:o,n,_,M,_,V,z1=face_pose(b,p)
                                except ERROR:continue
                                if z1>end or math.dist(n,M[2::3])>1e-12:continue
                                inv=tuple(-sum(o[k]*M[k*3+j]for k in range(3))for j in range(3))
                                if math.dist(inv,V)>1e-12:continue
                                k=tuple(o)+tuple(n)+tuple(M)
                                transforms.setdefault(k,('faceLiteral' if p in literals else 'faceShort',p,o,n,M))
                            placement_cache[array_key]=sorted(transforms.values())
                        choices=placement_cache[array_key]
                        if len(choices)!=1:
                            C['noUniquePose']+=1
                            continue
                        mode,at,o,n,M=choices[0]
                        samples=[]
                        for k,row in enumerate(points):
                            _,start,end0,data,*_=row
                            u,v=struct.unpack_from('<dd',b,data+2)
                            if not all(math.isfinite(w)for w in (u,v)):continue
                            world=[o[j]+M[j*3]*u+M[j*3+1]*v for j in range(3)]
                            word=struct.unpack_from('<I',b,start+6)[0]
                            flip=lambda a,d:[o[j]+M[j*3]*u*a+M[j*3+1]*v*d for j in range(3)]
                            samples.append([k,start,word,world,[flip(-1,1),flip(1,-1),flip(-1,-1)]])
                        C['withPose:'+mode]+=1
                        R.append(dict(file=h,stream=i,code=code,owner=owner,word=key,nameAt=name_at,
                                      child=child,range=[p0,p1],samples=samples,normal=n,poseAt=at,mode=mode,poseFlags=[b[at+48],b[at+49+72*b[at+48]+32]] if mode!='datum' else []))
                C['foundArray']+=bool(ch)
                if ch:
                    C.update(c)
                    D[code].update(c)
                    E[f'{h}:{owner}'].update(c)
    assert not jobs
    print(json.dumps(dict(counts=C,byCode=D,byOwner=E,rows=R),indent=1,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
