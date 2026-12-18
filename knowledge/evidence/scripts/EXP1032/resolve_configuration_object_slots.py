"""Resolve compact configuration references through a replayed object table."""
from collections import Counter
import json
import lzma
from pathlib import Path
import struct
import sys

B = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B/'EXP191'))
from manager import inputs,u16,u32

FRAME = struct.pack('<I',2)+bytes(6)


def load(path):
    return {r['file']:r for r in json.loads(lzma.decompress(path.read_bytes()))['rows']}


def run(root,maps,owner_path,parameter_path,property_path):
    O,V,P = (load(x) for x in (owner_path,parameter_path,property_path))
    totals, results, seen = Counter(), [], set()
    for f in inputs(root,maps):
        file = f['sha']
        r = O.get(file)
        if r is None or not r['refs'] or file in seen:
            continue
        seen.add(file)
        v,p = V[file],P[file]
        b = f['streams'][r['stream']]['data']
        events = sorted(
            [(x['at'],'part',x['feature']) for x in r['owners']]
            +[(x['at'],'parameter',x['feature']) for x in v['parameters']]
            +[(x['at'],'link',x['id']) for x in r['refs']]
            +[(x['at'],'helper',x['pid']) for x in p['properties']])
        assert len({a for a,*_ in events})==len(events)
        index,classes,slots = 1,{},{}
        for a,kind,value in events:
            tag = u16(b,a)
            if tag==0xffff:
                assert kind not in classes
                classes[kind]=index
                index+=1
            else:
                assert kind in classes and tag==(0x8000|classes[kind])
            slots[index]=(a,kind,value)
            index+=1
        assert classes['link']==p['referenceClass']
        assert classes.get('helper')==p['helperClass']
        anchors = [(q['nameEnd']+16,'named',q['id']) for q in r['refs']]
        anchors.extend((q['stop'],'property',q['config']) for q in p['properties'])
        C, found, counts = Counter(), [], []
        for at,anchor,configuration in sorted(anchors):
            q=at
            C['anchors']+=1
            while q+14<=len(b) and b[q+2:q+12]==FRAME:
                number,kind_word = u16(b,q),u16(b,q+12)
                where,kind,value = slots[number]
                assert where<q and kind_word=={'part':128,'parameter':8}[kind]
                dest = next(g['id'] for g in r['refs'] if g['at']>where)
                assert dest==configuration
                C['references']+=1
                C[kind]+=1
                C[anchor]+=1
                C['beforeShift']+=b[q:q+10]==FRAME
                C['afterShift']+=b[q+4:q+14]==FRAME
                found.append(dict(at=q,anchorAt=at,anchorKind=anchor,configuration=configuration,
                                  slot=number,dest=where,kind=kind,id=value,kindWord=kind_word))
                q+=14
            first = next((a for a,k,_ in events if a>=q),len(b))
            if first==q+2 and first<len(b):
                next_link = next((g['at'] for g in r['refs'] if g['at']>q),len(b))
                amount = sum(k=='part' and first<=a<next_link for a,k,_ in events)
                assert u16(b,q)==amount
                counts.append(dict(at=q,value=amount,nextStart=first,nextLink=next_link))
                C['nextGroupCounts']+=1
        assert len({q['at'] for q in found})==len(found)
        totals.update(C)
        results.append(dict(file=file,code=f['version'],stream=r['stream'],firstUnusedSlot=index,
                            classSlots=classes,counts=C,references=found,objectCounts=counts))
    assert set(P)==seen and totals['references']==1505
    print(json.dumps(dict(counts=totals,rows=sorted(results,key=lambda x:x['file'])),indent=1))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
