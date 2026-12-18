"""EXP-866. Read the collar's three local references and nested face selection."""
from pathlib import Path
import json
import struct
import sys

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{i}') for i in (837,790)]
from read_versioned_split_selections import inputs,candidates,features_tag
from verify_template_radii import read_parameter

SHA='dd156283'
MARK=bytes.fromhex('7dc39425ad49b254')*2
OWNER=46
STAMP=1776249085
TYPES=(0x8101,0x810a,0x8183,0x8186)


def find_names(b,a,z):
    out=[]
    for p in range(a,z-20):
        tag,ctx,ref,doc,owner,stamp,key=struct.unpack_from('<4H3I',b,p)
        if tag in TYPES and (ctx,ref,doc)==(0,0x8103,262):
            assert (owner,stamp) in ((33,1776249001),(43,1776249061))
            out.append([p+8,tag,owner,stamp,key])
    return out


def main(root,maps):
    f,=[q for q in inputs(root,maps) if q['sha'].startswith(SHA)]
    s=f['streams'][9];b=s['data']
    assert f['version']==15000 and s['type']=='Config-N-ResolvedFeatures'
    assert (24085,24111,46,'面取り1') in list(candidates(b,features_tag(b)))
    assert struct.unpack_from('<H',b,24535)==(5,)
    entries=[]
    fields=[]
    def mark(a,z,k):
        fields.append([SHA,9,a,z,'nestedChamferSelector.'+k])
    for j,(a,z) in enumerate(zip((24537,24705,24873,25021,25161),(24705,24873,25021,25161,25309)),1):
        assert b[a:a+18]==bytes.fromhex('308101000000000000000400000000020000')
        assert b[a+22:a+38]==MARK
        owner=24443+20*(j-1)
        assert struct.unpack_from('<3I',b,owner)==(OWNER,STAMP,j)
        names=find_names(b,a+38,z)
        assert len(names)==4
        mark(owner,owner+12,'resultFaceName')
        for p,*_ in names:
            mark(p,p+12,'earlierSupportName')
        entries.append(dict(slot=j,wrapper=a,names=names))
    words=[]
    assert b[25309:25313]==bytes.fromhex('55800300')
    for j in range(3):
        a=25313+148*j
        assert b[a:a+6]==bytes.fromhex('2d812d800200')
        assert struct.unpack_from('<2I',b,a+11)==(102,102)
        word,=struct.unpack_from('<H',b,a+84)
        assert word==466-9*j
        words.append([a,word])
        mark(a+84,a+86,'localSelectedWrapper')
    start,end=25761,25987
    assert b[start-4:start]==bytes.fromhex('55800100') and b[end:end+4]==bytes.fromhex('55800000')
    assert b[start:start+6]==bytes.fromhex('6a812d800200') and b[start+47:start+63]==b'\xff'*16
    assert struct.unpack_from('<2I',b,start+11)==(102,102)
    assert b[start+84:start+86]==bytes.fromhex('ff80')
    assert b[start+106:start+122]==MARK
    inner,=struct.unpack_from('<H',b,start+99)
    names=find_names(b,start+122,end)
    assert len(names)==inner==3 and [q[0] for q in names]==[25893,25921,25951]
    mark(start-4,start-2,'nestedGroupTag')
    mark(start-2,start,'nestedGroupCount')
    mark(start,start+11,'unknownNestedPrefix')
    mark(start+11,start+19,'nestedBodyAtom')
    mark(start+19,start+84,'unknownNestedContext')
    mark(start+84,start+86,'nestedObjectTag')
    mark(start+86,start+99,'unknownNestedObjectHead')
    mark(start+99,start+101,'nestedNameCount')
    mark(start+101,start+114,'unknownNestedObjectWords')
    tails=[start+114]
    for p,*_ in names:
        if p-8>tails[-1]:
            mark(tails[-1],p-8,'unknownNestedBetweenNames')
        mark(p-8,p,'nestedNameHeader')
        mark(p,p+12,'nestedSupportName')
        tails.append(p+12)
    mark(tails[-1],end,'unknownNestedTail')
    p,d=read_parameter(b,26662,'D1')
    q,angle=read_parameter(b,28459,'D2')
    assert (p,d,q,angle)==(26694,.0002,28491,.78539816339745)
    print(json.dumps(dict(file=f['sha'],stream=9,owner=OWNER,stamp=STAMP,bodyAtom=102,
                          words=words,wrappers=entries,nested=names,fields=fields,
                          distance=d,angle=angle),separators=(',',':')))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
