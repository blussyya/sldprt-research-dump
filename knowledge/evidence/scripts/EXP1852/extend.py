from pathlib import Path
import sys
src=Path(sys.argv[1]).read_text()
parent=Path(__file__).parent
src=src.replace('prior={',(parent/'projection.inc').read_text()+'\nprior={')
src=src.replace('counts=Counter(); shape_counts',"""old_grid=json.load(open(sys.argv[2]))
grids={(h,s,j,g[0]):d for h,s,j,d,gs in old_grid['original']['frames'] for g in gs
       if g[1]==11 and any(x.get('nonzeroTranslation') for x in g[2])}
assert len(grids)==313
counts=Counter(); shape_counts""")
a=src.index("            counts['bsplineSupports']")
b=src.index("    assert not old",a)
src=src[:a]+'''            g=grids.get((*k,source[id].get('n')))
            if not g: continue
            assert f['expandedDigest']==g
            counts['matchedSupportSlots']+=1
            counts['matchedRowUses']+=n
            e,s=layout[id]
            if e: row_reject[e]+=n;continue
            if c['kind']!=4: row_reject['notFourWordsPerRow']+=n;continue
            proj=projection(s)
            if not proj:row_reject['noIndependentCovector']+=n;continue
            mode,a,d,w,lo,hi=proj
            counts[mode+'SupportSlots']+=1
            ch=bytes.fromhex(c['data'][2])
            for j in range(n):
                raw=xyz[3*j:3*j+3]; x=tuple(map(num,raw))
                assert all(q is not None for q in x)
                lam=dot(minus(x,a),w)/dot(d,w)
                z=lo+(hi-lo)*lam
                base=(4*j+2*slot)*8
                u,v=vals[4*j+2*slot:4*j+2*slot+2]
                if locate(s[0][0],num(u)) is None or locate(s[0][1],num(v)) is None:
                    row_reject['orderedCentreOutside']+=1; continue
                tests={'ordered':v,'U':u,'other1':vals[4*j+2*(1-slot)],'other2':vals[4*j+2*(1-slot)+1]}
                for sh in (-8,-4,-2,2,4,8):
                    p0=base+8+sh
                    if 0<=p0 and p0+8<=32*n:tests[str(sh)]=ch[p0:p0+8]
                valid=lambda zz,bb: num(bb) is not None and rounding_cell(zz,bb)
                matches=sorted(nm for nm,bb in tests.items() if valid(z,bb))
                r='exact' if z==num(v) else 'rounded' if 'ordered' in matches else 'miss'
                rev=valid(hi-(hi-lo)*lam,v)
                consistent=locate(s[0][1],z) is not None
                result.append([*k,c['id'],id,slot,j,c['data'][0]+base+8,c['chart'][0]+24*j,mode,r,matches,rev,consistent])
'''+src[b:]
src=src[:src.index('print(json.dumps(dict(counts=')]
del sys.argv[1]
exec(compile(src+'\nprint(json.dumps(dict(counts=counts,refusedRows=row_reject,rows=sorted(result)),sort_keys=True,separators=(\",\",\":\")))','<chart projection>','exec'),{'__file__':__file__})
