"""Confirm the additional sparse overlays and full indexes without altering the prior maps."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys

root=Path(sys.argv[1]).resolve()
ranges=Path(sys.argv[2]).resolve()
prior=Path(sys.argv[3]).resolve()
aliases=Path(sys.argv[4]).resolve()
links=Path(sys.argv[5]).resolve()
fins=Path(sys.argv[6]).resolve()
chartAxis=Path(sys.argv[7]).resolve()
vertexPoint=Path(sys.argv[8]).resolve()
lineRoles=Path(sys.argv[9]).resolve()
chartAngle=Path(sys.argv[10]).resolve()
mixedCurve=Path(sys.argv[11]).resolve()
chartScale=Path(sys.argv[12]).resolve()
sharedGeometry=Path(sys.argv[13]).resolve()
spPrecision=Path(sys.argv[14]).resolve()
surfaceAux=Path(sys.argv[15]).resolve()
surfaceInterval=Path(sys.argv[16]).resolve()
planes=Path(sys.argv[17]).resolve()
otherSurface=Path(sys.argv[18]).resolve()
limits=Path(sys.argv[19]).resolve()
curveChildren=Path(sys.argv[20]).resolve()
roundedChart=Path(sys.argv[21]).resolve()
splineChart=Path(sys.argv[22]).resolve()
attributeHeads=Path(sys.argv[23]).resolve()
torusAngles=Path(sys.argv[24]).resolve()
nurbsArrays=Path(sys.argv[25]).resolve()
spDependencies=Path(sys.argv[26]).resolve()
attrFieldNames=Path(sys.argv[27]).resolve()
chartHeader=Path(sys.argv[28]).resolve()
knotCodes=Path(sys.argv[29]).resolve()
trimSense=Path(sys.argv[30]).resolve()
chartCoordinates=Path(sys.argv[31]).resolve()
companionSlots=Path(sys.argv[32]).resolve()
surfaceArrays=Path(sys.argv[33]).resolve()
singleSupport=Path(sys.argv[34]).resolve()
sys.path.insert(0,str(root/'EXP1693'))
import union

standard=union.Index

class Index:
    def __new__(cls,name,proof,offsets,base):
        if name not in ('curveAlias','onCurve','finRoles','chartAxis','vertexPoint','lineRoles','chartAngle','mixedCurve','chartScale','sharedGeometry','spPrecision','surfaceAux','surfaceInterval','planes','otherSurface','limits','curveChildren','roundedChart','splineChart','attributeHeads','torusAngles','nurbsArrays','spDependencies','attrFieldNames','chartHeader','knotCodes','trimSense','chartCoordinates','companionSlots','surfaceArrays','singleSupport'):
            return standard(name,proof,offsets,base)
        obj=super().__new__(cls)
        obj.name=name
        n,want,span_count,nframes={
            'curveAlias':(1697,86,43,8),
            'onCurve':(1700,132216,66108,289),
            'finRoles':(1704,198330,132219,289),
            'chartAxis':(1709,32,4,1),
            'vertexPoint':(1708,245880,122940,271),
            'lineRoles':(1714,194366,96675,260),
            'chartAngle':(1715,2672,334,7),
            'mixedCurve':(1719,216018,102630,150),
            'chartScale':(1721,216,27,1),
            'sharedGeometry':(1725,60610,25664,62),
            'spPrecision':(1726,19696,2462,33),
            'surfaceAux':(1731,29876,12576,41),
            'surfaceInterval':(1733,43376,2711,18),
            'planes':(1735,68540,34250,258),
            'otherSurface':(1738,65048,32309,141),
            'limits':(1741,16656,694,14),
            'curveChildren':(1742,33454,14148,79),
            'roundedChart':(1744,21552,2576,4),
            'splineChart':(1745,624,39,2),
            'attributeHeads':(1753,11576,5780,289),
            'torusAngles':(1751,1152,144,1),
            'nurbsArrays':(1759,37174,16148,48),
            'spDependencies':(1762,16030,7386,33),
            'attrFieldNames':(1763,7166,3583,289),
            'chartHeader':(1764,16704,2088,14),
            'knotCodes':(1767,4037,4037,48),
            'trimSense':(1768,6096,6096,64),
            'chartCoordinates':(1771,85488,3562,13),
            'companionSlots':(1774,3968,496,4),
            'surfaceArrays':(1776,10400,4215,25),
            'singleSupport':(1778,21352,2669,6),
        }[name]
        if name in ('torusAngles','attrFieldNames','chartCoordinates') or (name=='surfaceArrays' and not (Path(proof)/'delta.sha256').exists()):
            manifest=[tuple(t.split()) for t in (Path(proof)/'SHA256SUMS').read_text().splitlines()]
            expected,= [d for d,nm in manifest if nm=='delta.json']
        else:
            expected=(Path(proof)/'delta.sha256').read_text().strip()
        b=Path(offsets).read_bytes()
        assert sha256(b).hexdigest()==expected
        short={(h[:8],i,j):(h,i,j) for h,i,j in base}
        assert len(short)==len(base)==289
        rows=json.loads(b); obj.spans={}
        for h,i,j,v in rows:
            k=(h,i,j) if name in ('torusAngles','attrFieldNames','chartCoordinates') or (name=='surfaceArrays' and len(h)==64) else short[h,i,j]
            assert k in base
            assert k not in obj.spans
            assert all(len(row)==5 and row[-2:]==[n,'plain'] for row in v)
            union.checks(v,base[k]['bytes'])
            obj.spans[k]=v
        assert len(rows)==len(obj.spans)
        assert sum(bool(v) for v in obj.spans.values())==nframes
        assert sum(map(len,obj.spans.values()))==span_count
        assert sum(z-a for v in obj.spans.values() for a,z,*_ in v)==want
        return obj

    def frame(self,k):
        return self.spans.get(k,[])

union.Index=Index
ix=[
    ('attributes',1687,'attributes'),
    ('precision',1690,'precision'),
    ('carriers',1691,'carriers'),
    ('genericAttributes',1694,'generic-attributes'),
    ('storedIds',1698,'node-ids'),
    ('values',1703,'values'),
    ('extendedIds',1707,'extended-ids'),
    ('definitionCodes',1712,'definitions'),
    ('loopFace',1718,'loop-face'),
    ('attributeLinks',1724,'attribute-links'),
    ('vertexShellAttr',1729,'vertex-shell-heads'),
    ('typeIds',1732,'type-ids'),
    ('lineSense',1737,'line-sense'),
    ('faceSense',1739,'face-sense'),
]
opts=[]
for name,n,stem in ix:
    opts.extend(('--index', name,str(root/f'EXP{n}'/'proof.json.xz'),str(ranges/(stem+'.ndjson'))))
opts.extend(('--chart',str(root/'EXP1689/proof.json.xz'),str(root/'EXP1689/overlay.json')))
opts.extend(('--index','curveAlias',str(root/'EXP1697'),str(aliases)))
opts.extend(('--index','onCurve',str(root/'EXP1700'),str(links)))
opts.extend(('--index','finRoles',str(root/'EXP1704'),str(fins)))
opts.extend(('--index','chartAxis',str(root/'EXP1709'),str(chartAxis)))
opts.extend(('--index','vertexPoint',str(root/'EXP1708'),str(vertexPoint)))
opts.extend(('--index','lineRoles',str(root/'EXP1714'),str(lineRoles)))
opts.extend(('--index','chartAngle',str(root/'EXP1715'),str(chartAngle)))
opts.extend(('--index','mixedCurve',str(root/'EXP1719'),str(mixedCurve)))
opts.extend(('--index','chartScale',str(root/'EXP1721'),str(chartScale)))
opts.extend(('--index','sharedGeometry',str(root/'EXP1725'),str(sharedGeometry)))
opts.extend(('--index','spPrecision',str(root/'EXP1726'),str(spPrecision)))
opts.extend(('--index','surfaceAux',str(root/'EXP1731'),str(surfaceAux)))
opts.extend(('--index','surfaceInterval',str(root/'EXP1733'),str(surfaceInterval)))
opts.extend(('--index','planes',str(root/'EXP1735'),str(planes)))
opts.extend(('--index','otherSurface',str(root/'EXP1738'),str(otherSurface)))
opts.extend(('--index','limits',str(root/'EXP1741'),str(limits)))
opts.extend(('--index','curveChildren',str(root/'EXP1742'),str(curveChildren)))
opts.extend(('--index','roundedChart',str(root/'EXP1744'),str(roundedChart)))
opts.extend(('--index','splineChart',str(root/'EXP1745'),str(splineChart)))
opts.extend(('--index','attributeHeads',str(root/'EXP1753'),str(attributeHeads)))
opts.extend(('--index','torusAngles',str(root/'EXP1751'),str(torusAngles)))
opts.extend(('--index','nurbsArrays',str(root/'EXP1759'),str(nurbsArrays)))
opts.extend(('--index','spDependencies',str(root/'EXP1762'),str(spDependencies)))
opts.extend(('--index','attrFieldNames',str(root/'EXP1763'),str(attrFieldNames)))
opts.extend(('--index','chartHeader',str(root/'EXP1764'),str(chartHeader)))
opts.extend(('--index','knotCodes',str(root/'EXP1767'),str(knotCodes)))
opts.extend(('--index','trimSense',str(root/'EXP1768'),str(trimSense)))
opts.extend(('--index','chartCoordinates',str(root/'EXP1771'),str(chartCoordinates)))
opts.extend(('--index','companionSlots',str(root/'EXP1774'),str(companionSlots)))
opts.extend(('--index','surfaceArrays',str(root/'EXP1776'),str(surfaceArrays)))
opts.extend(('--index','singleSupport',str(root/'EXP1778'),str(singleSupport)))
for n,stem in [(1698,'node-ids'),(1703,'values'),(1707,'extended-ids'),(1712,'definitions'),(1718,'loop-face'),(1724,'attribute-links'),(1729,'vertex-shell-heads'),(1732,'type-ids'),(1737,'line-sense'),(1739,'face-sense')]:
    assert sha256((ranges/(stem+'.ndjson')).read_bytes()).hexdigest()==(root/f'EXP{n}'/'range-cache.sha256').read_text().strip()
p=root/'EXP1696/project_residual.py'
sys.argv=[str(p),str(root/'EXP1688/proof.json.xz'),str(prior),str(root/'EXP1670/proof.json.xz'),*opts]
runpy.run_path(str(p),run_name='__main__')
