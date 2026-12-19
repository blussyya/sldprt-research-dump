"""Test whether shifting the angular count threshold can fit the verified faces."""
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import sys

FIXED_STEP = math.pi/12


def dot(u, v):
    return sum(a*b for a,b in zip(u,v))


def cross(u, v):
    a,b,c = u
    x,y,z = v
    return (b*z-c*y,c*x-a*z,a*y-b*x)


def unit(x):
    n = math.sqrt(dot(x,x))
    return tuple(a/n for a in x)


def short_angle(a):
    v = abs(a) % math.tau
    return min(v, math.tau-v)


def interval(a, b):
    turn = (b-a+math.pi) % math.tau-math.pi
    return min(a,a+turn),max(a,a+turn)


def angular_inputs(chart):
    u,v,axis = chart['u'],chart['v'],chart['axis']
    native = chart['native']
    norm = unit(native['axis'])
    x = unit(native['x'])
    y = cross(norm,x)
    left,right = (math.atan2(dot(w,y),dot(w,x)) for w in (u,v))
    direct = abs(math.atan2(dot(v,cross(axis,u)),dot(v,u)))
    angles = dict(earlierAtan2=direct)
    angles['earlierAcos'] = math.acos(max(-1,min(1,dot(unit(u),unit(v)))))
    angles['nativeFrameDifference'] = short_angle(right-left)
    phases = dict(nativeFrame=interval(left,right))
    for j,t in enumerate(native.get('ends') or []):
        if not t or abs(dot(unit(t['c']['n']),norm))<1-1e-10:
            continue
        angle = short_angle(t['end']-t['start'])
        if abs(angle-direct)<1e-6:
            angles[f'circularEnd{j}'] = angle
            phases[f'circularEnd{j}'] = interval(t['start'],t['end'])
    if 'circularEnd0' in angles and 'circularEnd1' in angles:
        both = (angles['circularEnd0'],angles['circularEnd1'])
        angles['eitherEndMinimum'] = min(both)
        angles['eitherEndMaximum'] = max(both)
    return angles, phases


def chord_step(diagonal, radius):
    deviation = .025*diagonal/(6+1.6*21)
    return min(FIXED_STEP,2*math.acos(max(-1,min(1,1-deviation/radius))))


def phase_count(a, b, step):
    p,q = a/step,b/step
    if abs(p-round(p)) < 1e-10:
        p = round(p)
    if abs(q-round(q)) < 1e-10:
        q = round(q)
    return math.ceil(q)-math.floor(p)


def sample(ordered, intervals):
    charts = {}
    for q in json.loads(intervals.read_text()):
        for row in q['checked']:
            r = row['result']
            if 'chart' in r:
                charts[q['file'],q['stream'],q['parent'],row['edge'],r['face']] = r['chart']
    for f in json.loads(ordered.read_text()):
        for r in f['rows']:
            if len(r['checks']) != 1:
                continue
            a, = r['checks']
            if a['gridError'] > 4e-5 or a['endRows'] != a['vertices']:
                continue
            key = f['file'],r['stream'],r['parent'],r['edge'],r['face']
            c = charts.get(key)
            if not c or not c.get('native') or not r['storedBox']:
                continue
            yield f['file'][:8],r,a,c


def main(original, original_intervals, net, net_intervals):
    bounds = defaultdict(list)
    phase_stats = defaultdict(Counter)
    baseline = defaultdict(Counter)
    identities = []
    for label, scores, intervals in (('original',original,original_intervals),('net',net,net_intervals)):
        for file,r,a,c in sample(scores,intervals):
            n = a['size']
            assert n>1
            code,face,parent = r['code'],r['face'],r['parent']
            diagonal,radius = r['storedBox']['diagonal'],r['radius']
            steps = dict(fixed15degrees=FIXED_STEP,storedChord=chord_step(diagonal,radius))
            angles,phases = angular_inputs(c)
            assert len(angles)==7
            base = math.ceil(a['angle']/steps['storedChord']-1e-10)
            summary = baseline[label]
            summary['regular'] += 1
            summary['baselineCountMatches'] += base==n
            for step_name,step in steps.items():
                for name,angle in angles.items():
                    units = angle/step
                    witness = (file,code,face,n,units)
                    for scope in (label,str(code),'all'):
                        bounds[scope,name,step_name].append((units-n,units-(n-1),witness))
                for name,(lo,hi) in phases.items():
                    count = phase_count(lo,hi,step)
                    counts = phase_stats[label,name,step_name]
                    counts['checked'] += 1
                    counts['correct'] += count==n
            if file=='41b71219' and face in (2537,2558):
                identities.append(dict(file=file,code=code,face=face,parent=parent,expected=n,
                    radiusMetres=radius,diagonalMetres=diagonal,mode=a['ordered']['mode'],
                    storedChordRatios={k:v/steps['storedChord'] for k,v in angles.items()},
                    phaseCounts={k:phase_count(lo,hi,steps['storedChord']) for k,(lo,hi) in phases.items()}))
    certificates = []
    for (scope,angle,step),rows in sorted(bounds.items()):
        low = max(rows,key=lambda x:x[0])
        high = min(rows,key=lambda x:x[1])
        lower,upper = max(0,low[0]),high[1]
        certificates.append(dict(scope=scope,angle=angle,step=step,count=len(rows),lower=lower,
            upperExclusive=upper,hasSolution=lower<upper,lowerWitness=low[2],upperWitness=high[2]))
    print(json.dumps(dict(baseline=baseline,certificates=certificates,pair=identities,
        phases=[(k,v) for k,v in sorted(phase_stats.items())]),indent=1,sort_keys=True))


if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
