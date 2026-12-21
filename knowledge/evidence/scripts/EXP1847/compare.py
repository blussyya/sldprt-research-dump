import json
import sys
new,=json.load(sys.stdin)
group,=new['groups']
geom=group.pop('geom')
old=[x for x in json.load(open(sys.argv[1])) if x['h']==new['h']]
assert old==[new]
group.pop('top')
assert [x for x in json.load(open(sys.argv[2])) if x['h']==new['h']]==[new]
print(json.dumps(dict(h=new['h'],cfg=new['cfg'],save=new['save'],localStreamDigest=new['localStreamDigest'],
                      frame=group['frame'],stream=group['stream'],atom=group['atom'],body=group['body'],
                      expandedDigest=group['digest'],**geom),sort_keys=True,separators=(',',':')))
