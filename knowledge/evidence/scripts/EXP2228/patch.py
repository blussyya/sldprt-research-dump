from pathlib import Path
import sys
p,d=map(Path,sys.argv[1:])
s=p.read_text()
def patch(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
patch('C=Counter();out=[]',(d/'center.inc').read_text()+'\nC=Counter();out=[]')
patch('    grouped={};owners=defaultdict(set);records=[]','    grouped={};owners=defaultdict(set);records=[]; CT={};CW=defaultdict(dict)')
patch("        assert g[:2]==(R,cell(circle['vals']['radius'][0]))", """        assert g[:2]==(R,cell(circle['vals']['radius'][0]))
        # Both copies describe one centre-line in its fixed transverse frame.
        cb=[cell(w) for k0,w in enumerate(c['vals']['pvec']) if k0!=j]
        mb=[cell(w) for k0,w in enumerate(circle['vals']['centre']) if k0!=j]
        key=c['id']
        prevBox=CT.get(key,cb)
        CT[key]=[(max(k[0],m[0],p[0]),min(k[1],m[1],p[1])) for k,m,p in zip(cb,mb,prevBox)]
        assert all(a<=b for a,b in CT[key])""")
patch("            g[2][k]=(j,M[j],lo,hi);owners[k].add(c['id'])", """            rawCells=[cell(w) for k0,w in enumerate(W) if k0!=j]
            J=CW[c['id']]
            assert k not in J or J[k]==rawCells
            J[k]=rawCells
            g[2][k]=(j,M[j],lo,hi);owners[k].add(c['id'])""")
patch("        groups.append(z)", """        verdict,checks=qualify_center(R,CW[n],CT[n],B)
        z.update(commonCentreAndRadius=verdict,centreSubintervalsChecked=checks)
        C['commonCentreAndRadius:'+verdict]+=1
        groups.append(z)""")
print(s,end='')
