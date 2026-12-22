from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
s=s.replace('C=Counter();entries=[];seen=set();accepted=set();codes=set()','C=Counter();entries=[];seen=set();accepted=set();codes=set(); results=[]')
point='                accepted.add(h);codes.add(c)'
assert s.count(point)==1
s=s.replace(point,point+'''
                if not flags['nextLiteral']:
                    lit=[p for p in rr if p['kind']=='directional' and b[p['at']:p['nodeAt']]==L.D and p['at']<end]
                    assert len(lit)==1
                    q=lit[0];assert b[q['nameEnd']:q['end']] and q['end']-q['nameEnd']==68
                    same= r['kind']=='directional' and end-y==68 and b[y:end]==b[q['nameEnd']:q['end']]
                    shifted=[d for d in (-4,-2,2,4) if r['kind']=='directional' and end-y==68
                                          and b[y+d:end+d]==b[q['nameEnd']:q['end']]]
                    angles= r['kind']=='directional' and b[y+36:y+52]==b[q['nameEnd']+36:q['nameEnd']+52]
                    sameTopic=r['kind']=='directional' and r['ordinal']==q['ordinal']
                    assert t['end']-t['nameEnd']==68
                    nextTail=b[t['nameEnd']:t['end']]==b[q['nameEnd']:q['end']]
                    nextAngles=b[t['nameEnd']+36:t['nameEnd']+52]==b[q['nameEnd']+36:q['nameEnd']+52]
                    nextShift=[d for d in (-4,-2,2,4) if b[t['nameEnd']+d:t['end']+d]==b[q['nameEnd']:q['end']]]
                    fullBody=b[r['bodyAt']:r['end']]==b[q['bodyAt']:q['end']]
                    results.append([h,i,c,a,z,y,end,r['kind'],r['ordinal'],q['at'],q['nameEnd'],q['end'],
                                    same,shifted,angles,sameTopic,fullBody,b[end:z]==b[q['end']:q['end']+2],nextTail,nextAngles,nextShift])
''')
s=s[:s.index("print(json.dumps(dict(counts=")]+"""print(json.dumps(dict(counts=C,rows=sorted(results)),sort_keys=True,separators=(',',':')))\n"""
print(s,end='')
