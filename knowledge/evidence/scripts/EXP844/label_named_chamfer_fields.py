"""EXP-844. Label the face stamps and keys checked against ordered earlier FINs."""
import json
from pathlib import Path
import sys


def main(archive,native,dest):
    A=json.loads(archive.read_bytes())
    N,=json.loads(native.read_bytes())
    S,=N['states']
    assert A['file'].startswith(N['file']) and A['stream']==N['stream']
    assert S['priorFeature']==A['priorFeature'] and S['atom']==A['atom']
    assert len(S['rows'])==len(A['rows'])==20
    fields=[]
    roles=('positiveFinKey','negativeFinKey','startFaceKey','endFaceKey')
    for U,V in zip(A['rows'],S['rows']):
        assert U['named']==V['archive'] and V['endpointOrder']==[True,False]
        assert len(U['nameFrames'])==len(V['nameStampKey'])==4
        for j,((at,_,fid,key),(owner,stamp,num)) in enumerate(zip(U['nameFrames'],V['nameStampKey'])):
            assert fid==owner and num==key and stamp>0
            fields.append([N['file'],N['stream'],at+12,at+16,'namedChamfer.nativeFaceStamp'])
            fields.append([N['file'],N['stream'],at+16,at+20,'namedChamfer.'+roles[j]])
    assert len(fields)==160==len(set(map(tuple,fields)))
    dest.write_text(json.dumps(dict(fields=fields),separators=(',',':'),sort_keys=True)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
