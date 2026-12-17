"""Count saved equation side forms without recording text or labels."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'EXP222'))
from equations import LHS, SIDE, inputs, string, u16


def u32(b,p):
    return int.from_bytes(b[p:p+4],'little')


def main(root,maps,ranges):
    report=Counter()
    by_code=defaultdict(Counter)
    records=[]
    index={(d,i):(rows,modern) for d,i,_,_,rows,modern in
           json.loads(gzip.decompress(ranges.read_bytes()))['ranges']}
    for f in inputs(root,maps):
        for st in f['streams']:
            v=index.get((f['sha'],st['id']))
            if v is None:
                continue
            rows,modern=v
            if not modern:
                assert not rows or all(u16(st['data'],r[2])==0 for r in rows)
                report['olderTextRows']+=len(rows)
                continue
            b=st['data']
            prev_side_tag=None
            for j,(p,a,z,_) in enumerate(rows):
                end,expr=string(b,a)
                assert end==z
                match=LHS.match(expr)
                assert match
                assert z+8<=len(b)
                h=b[z+1]
                declared=b.startswith(SIDE,z+6)
                q=z+6+(len(SIDE) if declared else 2)
                first_count=u16(b,q)
                report['checked']+=1
                report['firstCount'+str(first_count)]+=1
                report['prefixByte'+str(h)]+=1
                by_code[f['version']][f'byte{h}/count{first_count}']+=1
                report[('dimensionName' if '@' in match[1] else 'otherName')+
                       f'Byte{h}']+=1
                if first_count!=0:
                    continue
                left_end,left=string(b,q+2)
                start2=left_end+14
                end2,right=string(b,start2)
                assert end2+18<=len(b)
                assert left.strip().strip('"')==match[1]
                same_left=left==expr[:match.end()-1].strip()
                same_right=right.lstrip()=='='+expr[match.end():]
                normalized=(right.lstrip().removeprefix('=').strip()==
                            expr[match.end():].strip())
                assert normalized
                side_tag=u16(b,left_end+10)
                assert side_tag>=0x8000
                assert prev_side_tag in (None,side_tag)
                prev_side_tag=side_tag
                assert u16(b,left_end+12)==0
                assert u32(b,left_end+4)==1
                assert b[left_end:left_end+4]==bytes(4)
                assert b[end2:end2+8]==bytes(8)
                assert u16(b,left_end+8)==u16(b,end2+8)
                assert b[end2+10:end2+14]==bytes(4)
                indexed=u32(b,end2+14)==j
                assert indexed
                limit=end2+18
                if j+1<len(rows):
                    assert end2+34==rows[j+1][0]
                    tail_end,tail_text=string(b,end2+18)
                    assert tail_text=='' and tail_end==end2+22
                    report['interrowTail12Zero']+=b[tail_end:end2+34]==bytes(12)
                    report['interrowTail16']+=1
                    limit=end2+34
                report['locatedSideBytes']+=limit-q
                report['prefixEqualsInRight']+=right.lstrip().startswith('=')
                report['equalLeftAfterTrim']+=same_left
                report['equalRightAfterLeadingTrim']+=same_right
                report['equalRightNormalized']+=normalized
                records.append([f['sha'],f['version'],st['id'],j,p,q,left_end,start2,
                                end2,limit,same_left,same_right,normalized])
    return dict(counts=report,bySaveCode=by_code,zeroCountRanges=sorted(records))


if __name__=='__main__':
    print(json.dumps(main(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
