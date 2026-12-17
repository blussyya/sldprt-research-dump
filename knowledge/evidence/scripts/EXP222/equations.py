"""EXP-222. Count equation strings and test simple expressions against the keyword index."""
import ast
import gzip
import hashlib
import json
import math
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
for version in (183,191,195,210):
    sys.path.insert(0,str(BASE/f'EXP{version}'))
from arrays import inputs,u16
from header_logs import count,declare
from manager import string
from parameters import NUMBER,keyword

MGR=declare('moRelMgr_c')
REL=declare('moRelation_c')
SIDE=declare('moRelEquationSide_c')
VALUE=declare('moRelValue_c')
OP=declare('moRelOperator_c')
START=re.compile(rb'\xff\xfe\xff')
LHS=re.compile(r'^\s*"([^"\r\n]+)"\s*=')
TOKEN=re.compile(r'"([^"\r\n]+)"')


def relation_rows(b,p,n):
    assert b.startswith(REL,p)
    a=p+len(REL)
    e,v=string(b,a)
    assert LHS.match(v)
    items=[[p,a,e,v]]
    if n==1:
        return items
    groups=defaultdict(list)
    for match in START.finditer(b,e):
        q=match.start()
        t=u16(b,q-2)
        if not 0x8000<=t<65535:
            continue
        try:
            z,v=string(b,q)
        except (AssertionError,UnicodeError,struct.error,IndexError):
            continue
        if LHS.match(v):
            groups[t].append([q-2,q,z,v])
    matches=[arr for arr in groups.values() if len(arr)==n-1]
    assert len(matches)==1
    items+=matches[0]
    assert all(x[2]<=y[0] for x,y in zip(items,items[1:]))
    return items


def interval(values):
    if len(values)!=1:
        raise ValueError('more than one displayed value')
    x,=values
    m=NUMBER.fullmatch(x)
    if not m or m[1] or m[3]:
        raise ValueError('nonlinear or radius/angle label')
    text=m[2].replace(',','.')
    value=float(text)
    assert math.isfinite(value)
    half=.5*10**(-len(text.partition('.')[2]))+1e-10
    return value-half,value+half


def arithmetic(rhs,values):
    found=[]

    def name(match):
        found.append(interval(values.get(match[1],())))
        return 'v'+str(len(found)-1)

    exp=TOKEN.sub(name,rhs).strip()
    if not found or not re.fullmatch(r'[v0-9. ()+*/-]+',exp) or len(exp)>150:
        raise ValueError('unsupported expression')
    node=ast.parse(exp,mode='eval')

    def read(x):
        if isinstance(x,ast.Name) and re.fullmatch('v[0-9]+',x.id):
            return found[int(x.id[1:])]
        if isinstance(x,ast.Constant) and type(x.value) in (int,float):
            if not math.isfinite(x.value):
                raise ValueError('bad numeric constant')
            return x.value,x.value
        if isinstance(x,ast.UnaryOp) and type(x.op) in (ast.UAdd,ast.USub):
            a,z=read(x.operand)
            return (-z,-a) if isinstance(x.op,ast.USub) else (a,z)
        if isinstance(x,ast.BinOp) and type(x.op) in (ast.Add,ast.Sub,ast.Mult,ast.Div):
            a,b=read(x.left)
            c,d=read(x.right)
            if isinstance(x.op,ast.Add):
                return a+c,b+d
            if isinstance(x.op,ast.Sub):
                return a-d,b-c
            if isinstance(x.op,ast.Div):
                if c<=0<=d:
                    raise ValueError('division interval crosses zero')
                c,d=1/d,1/c
            combos=(a*c,a*d,b*c,b*d)
            return min(combos),max(combos)
        raise ValueError('unsupported syntax')

    return read(node.body)


def main(root,maps,dest):
    seen=set()
    g=Counter()
    spans=[]
    by_code=defaultdict(Counter)
    cases=[]
    for f in inputs(root,maps):
        sha,code=f['sha'],f['version']
        if sha in seen:
            continue
        seen.add(sha)
        xml=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        _,labels=keyword(xml) if xml else ({},{})
        for s in f['streams']:
            if s['type']!='Config-N':
                continue
            b=s['data']
            a=b.find(MGR)
            if a<0:
                g['withoutManager']+=1
                continue
            p,n=count(b,a+len(MGR))
            assert n<1024
            g['managers']+=1
            by_code[code]['managers']+=1
            if not n:
                g['empty']+=1
                g['emptyAndNoRelationDeclaration']+=b.find(REL,p)<0
                spans.append([sha,s['id'],a,p,[],False])
                continue
            g['nonempty']+=1
            rows=relation_rows(b,p,n)
            g['equations']+=len(rows)
            by_code[code]['equations']+=len(rows)
            modern=b.startswith(SIDE,rows[0][2]+6)
            g['managersWithFirstSideDeclaration']+=modern
            records=[]
            side_tags=set()
            for prev,t in enumerate(rows):
                x,y,z,expr=t
                lhs=LHS.match(expr)
                assert lhs is not None
                if modern:
                    g['sideRows']+=1
                    g['sideWord2or3']+=b[z+1] in (2,3)
                    side=u16(b,z+6)
                    g['tagAfterSideHeader']+=side>=0x8000
                    if prev==0:
                        assert b.startswith(SIDE,z+6)
                        sz=z+6+len(SIDE)
                    else:
                        side_tags.add(side)
                        sz=z+8
                    g['firstSideCountOne']+=u16(b,sz)==1
                    limit=rows[prev+1][0] if prev+1<len(rows) else len(b)
                    tok=TOKEN.sub('',expr[lhs.end():])
                    for k,decl in [('value',VALUE),('operator',OP)]:
                        at=b.find(decl,sz,limit)
                        if at<0:
                            continue
                        pos=at+len(decl)
                        stop,word=string(b,pos)
                        assert stop<=limit
                        g[k+'Declarations']+=1
                        if k=='value':
                            g['valueOccursInFormula']+=word in tok
                        else:
                            g['operatorEqualsSign']+=word=='='
                else:
                    g['withoutSideRows']+=1
                    g['noSideFollowedByZeroWord']+=u16(b,z)==0
                records.append([x,y,z,hashlib.sha256(b[y:z]).hexdigest()])
                try:
                    target=interval(labels.get(lhs[1],()))
                    calc=arithmetic(expr[lhs.end():],labels)
                except (ValueError,AssertionError,IndexError,SyntaxError,OverflowError):
                    continue
                same=max(target[0],calc[0])<=min(target[1],calc[1])
                g['expressionsCompared']+=1
                g['expressionsConsistent']+=same
                cases.append([sha[:8],s['id'],x,target,calc,same])
            g['managersWithOneRepeatedSideTag']+=len(side_tags)==1
            spans.append([sha,s['id'],a,p,records,modern])
    raw=json.dumps(dict(ranges=sorted(spans),comparisons=sorted(cases)),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(counts=g,bySaveCode=by_code,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
