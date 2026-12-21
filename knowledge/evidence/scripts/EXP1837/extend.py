"""Retain the published source and exact literal row guards."""
from pathlib import Path
import sys
src=Path(sys.argv[1]).read_text()
marker='prior={'
assert src.count(marker)==1
src=src.replace(marker,Path(__file__).with_name('interval.inc').read_text()+'\n'+marker)
a=src.index('                other=tuple')
b=src.index('    assert not old',a)
src=src[:a]+'''                ruv=vals[4*j+2*slot:4*j+2*slot+2]
                boxes=enclosure(s,*ruv)
                status=compare(boxes,raw)
                if boxes is not None:
                    assert any(all(a<=y<=b for y,(a,b) in zip(q,box)) for box in boxes)
                if c0 in ('exact','rounded'):
                    assert status=='overlap'
                clipped=any(a<max(axis[2][axis[0]],axis[3][0],axis[4][0]) or b>min(axis[2][axis[1]],axis[3][1],axis[4][1]) for (a,b),axis in zip(map(cell,ruv),s[0]))
                switched=compare(enclosure(s,*ruv[::-1]),raw) if locate(s[0][0],v) is not None and locate(s[0][1],u) is not None else 'centreOutside'
                pair=c['data'][0]+(4*j+2*slot)*8
                pos=c['chart'][0]+24*j
                cell_rows.append([*k,c['id'],id,slot,j,pair,pos,c0,status,0 if boxes is None else len(boxes),switched,clipped])
'''+src[b:]
src=src[:src.index('print(json.dumps(dict(counts=')]
del sys.argv[1]
exec(compile(src+'\nprint(json.dumps(dict(counts=counts,shapes=shape_counts,refusedRows=row_reject,rows=sorted(cell_rows)),sort_keys=True,separators=(\",\",\":\")))','<guarded interval check>','exec'),{'__file__':__file__})
