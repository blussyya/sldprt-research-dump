import json
import sys

p=json.load(sys.stdin)
sections={r['section']:r for r in p['sections']}
h,={r['h'] for r in p['bodies']}
frames=[]
for i in sorted({w['section'] for w in p['fields']}):
    s=sections[i]
    assert s['stream']=='LocalBodies' and not s['littleEndian']
    spans=[]
    for w in sorted([r for r in p['fields'] if r['section']==i],key=lambda w:w['offset']):
        start,end=w['offset'],w['offset']+8
        assert 0<=start<end<=s['expandedLength']
        assert not spans or spans[-1]['end']<=start
        spans.append({'start':start,'end':end,'field':w['kind']+'.'+w['field'],
                      'nativeNode':w['rawNode'],'state':w['state'],'wordBE':w['word']})
    frames.append({**s,'spans':spans})
assert len(frames)==5 and sum(len(x['spans']) for x in frames)==495
print(json.dumps({'h':h,'config':0,'frames':frames},sort_keys=True,separators=(',',':')))
