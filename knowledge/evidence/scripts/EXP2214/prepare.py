from pathlib import Path
import sys
p,d=map(Path,sys.argv[1:])
s=(p/'check.py').read_text()
mark='out=[]\n'
assert s.count(mark)==1
s=s.replace(mark,(d/'polygon.inc').read_text()+'\n'+mark)
s=s.replace("        checked=[]","        checked=[]; polys=[]")
mark="""            if len(f)==1 and f[0].get('closedCircle'):"""
insert="""            if 3<=len(f)<=16 and all(k=='LINE' for k in types):
                P=polygon(f,O,N0)
                if P is None:tag['result']='literalStrictConvexityOrLineGuardWithheld';continue
                pts,k=P
                tag.update(result='completeStrictConvexPolygonLoop',orientation=k,orderedVertices=[i['start']for i in f])
                polys.append((l['id'],pts,k))
                continue
"""
assert s.count(mark)==1;s=s.replace(mark,insert+mark)
mark="        if not checked or len(checked)!=len(row['loops']):"
insert="""        if polys:
            if len(polys)!=1 or len(checked)+1!=len(row['loops']):
                row['result']='notAllLoopsAdmittedWithOnePolygon';continue
            if not all(q[k] for k in ('allLoopBacklinks','literalLoopEnd','optionalPreviousLinksAgree','shellBodyRoutesAgree')):
                row['result']='faceRosterNotIndependentlyClosed';continue
            o,P,k=polys[0]
            row['result']=polygon_with_holes(P,k,N0,checked)
            if row['result']=='completeConvexPolygonOutline':
                row.update(outerLoop=o,innerLoops=[i for i,*v in checked])
            continue
"""
assert s.count(mark)==1
print(s.replace(mark,insert+mark),end='')
