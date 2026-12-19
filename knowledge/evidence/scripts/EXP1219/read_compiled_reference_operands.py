"""Check compiled equation reference operands against independently saved labels."""
from collections import Counter, defaultdict
from math import isfinite, pi
from pathlib import Path
import json
import re
import struct
import sys

S=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(S/f"EXP{n}")for n in (1040,195)]
from check_operand_headers import LHS,OP,TOKEN,WIDE,declare,net,original,string,typed_text,u16,inputs
from parameters import NUMBER as LABEL_VALUE, database, headers as read_manager_headers, keyword

NUMBER=re.compile(r"^(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")
OPERATORS=set("+-*/=()^,.<>")
VALUE=declare("moRelValue_c")
PROP=declare("moRelFileProperty_c")
WRAP=declare("moCustomPropRefWrapper_c")
COMP=declare("moCompCustomProperty_c")
DIMENSION_WIDTH={9000:(140,),10000:(140,),11000:(164,),12000:(176,),13000:(180,184),
                 15000:(180,184)}
PROPERTY_WIDTH={9000:(55,52),11000:(79,52),12000:(139,0),13000:(91,60),18000:(155,0)}


def short(b,p):
    return 0<=p and p+2<=len(b) and 32768<=u16(b,p)<65535


def text(b,a,stop):
    if a<0 or a+4>stop or not b.startswith(WIDE,a):
        return None
    try:z,v=string(b,a)
    except (AssertionError,IndexError,ValueError,UnicodeError,struct.error):return None
    return (z,v)if z<=stop else None


def candidates(b,p,stop,code):
    if p+18>stop:return []
    found=[]
    when=[]
    if short(b,p):
        when.append((p+2,False))
    elif b.startswith(PROP,p):
        when.append((p+len(PROP),True))
    for a,prop in when:
        if not prop and b[a:a+4]==bytes(4) and all(short(b,a+j)for j in (4,14,16)):
            value=struct.unpack_from("<d",b,a+6)[0]
            if isfinite(value):
                for n in DIMENSION_WIDTH.get(code,()):
                    if (q:=text(b,a+n,stop)):
                        found.append(("dimension",a,a+n,q[0],q[1],a+6,value,None,None))
        if b[a:a+2]!=bytes(2):continue
        forms=[]
        if all(short(b,a+j)for j in (2,4,6)) and u16(b,a+8)==2:
            if code in PROPERTY_WIDTH:
                x,n=PROPERTY_WIDTH[code]
                forms.append((a+x,n))
        elif b.startswith(WRAP,a+2) and b.startswith(COMP,a+2+len(WRAP)):
            shift=len(WRAP)+len(COMP)-4
            if code in (9000,11000,13000):
                x,n=PROPERTY_WIDTH[code]
                forms.append((a+x+shift,n))
            elif code==12000:
                forms.append((a+141,56))
        for x,skip in forms:
            if (q:=text(b,x,stop))and(q2:=text(b,q[0]+skip,stop)):
                found.append(("property",a,q[0]+skip,q2[0],q2[1],None,None,x,q[0]))
    return found


def label_comparison(v,labels):
    if len(labels)!=1:
        return None
    s,=labels
    m=LABEL_VALUE.fullmatch(s)
    if not m:return None
    _,raw,angle=m.groups()
    token=raw.replace(",",".")
    number=float(token)
    bound=(.5*10**(-len(token.partition(".")[2]))+1e-10)
    if angle:
        return abs(v-number*pi/180)<=bound*pi/180,"radians"
    for scale,unit in ((.001,"millimetres"),(.0254,"inches"),(.01,"centimetres"),(1,"metres")):
        if abs(v-number*scale)<=bound*scale:
            return True,unit
    return False,"noLengthConversion"


def witness(root,maps,target):
    W={}
    for p in inputs(root,maps):
        if p["sha"] not in target:continue
        ss={q["type"]:q for q in p["streams"]}
        key=ss.get("KeyWords",ss.get("KeyWords__ZLB"))
        words=keyword(key)[1] if key is not None else {}
        cfg={}
        for t in p["streams"]:
            m=re.fullmatch(r"(?:Contents/)?Config-(\d+)",t["name"])
            if m:cfg[t["id"]]=int(m[1])
        pmi,active=defaultdict(set),None
        mgr=ss.get("CMgrHdr2")
        if mgr is not None:
            try:
                found=[r[4]for r in read_manager_headers(mgr["data"],p["version"])[0]if r[3]]
                active=found[0]if len(found)==1 else None
            except (AssertionError,IndexError,ValueError,struct.error):
                pass
        saved=ss.get("PMISemanticDataDB")
        if saved is not None and active is not None:
            try:
                for row in database(saved,Counter())[0].values():
                    if b"cadText" not in row or len(row[b"dimItems"])!=1:continue
                    q=row[b"dimItems"][0]
                    pmi[row[b"cadText"].decode("utf-8")].add((q[b"dimSubType"].decode(),q[b"value"]))
            except (AssertionError,IndexError,KeyError,UnicodeError,ValueError,struct.error):
                pmi.clear()
        W[p["sha"]]=(words,cfg,active,pmi)
    return W


def compile_objects(fixtures, known, keywords):
    R={(r["file"],r["stream"],r["relation"]):r for r in known["rows"]}
    C=Counter()
    codes=defaultdict(Counter)
    results=[]
    for h,code,i,b,relations,_ in fixtures:
        words,cfg,active,pmi=keywords.get(h,({}, {}, None, {}))
        for ord,(record,f,end,_)in enumerate(relations):
            r=R.get((h,i,record))
            if r is None:continue
            _,text0,prev=r["operator"]
            e,formula=string(b,f)
            assert e==end
            side=formula[LHS.match(formula).end()-1:]
            tokens=TOKEN.findall(side)
            stop=relations[ord+1][0]if ord+1<len(relations)else len(b)
            spans=[]
            C["equations"]+=1
            for tok in tokens[1:]:
                if prev+16>stop or struct.unpack_from("<I",b,prev)[0]!=8:
                    C["missingPrefix"]+=1
                    break
                at=prev+16
                if NUMBER.match(tok)or tok in OPERATORS:
                    op=typed_text(b,at,stop,VALUE if NUMBER.match(tok)else OP)
                    if op is None or op[3]!=tok:
                        C["numericOrOperatorStop"]+=1
                        break
                    spans.append(dict(kind="numericOrOperator",at=prev,tag=at,text=op[1],end=op[2]))
                    prev=op[2]
                    continue
                C["referenceOpportunities"]+=1
                possible=[q for q in candidates(b,at,stop,code)if q[4].strip('"')==tok.strip('"')]
                if len(possible)!=1:
                    C["referenceUnassigned"]+=1
                    break
                kind,body,name,next_,_,number,value,scope,scopeEnd=possible[0]
                shifted=sum(any(q[4].strip('"')==tok.strip('"')for q in candidates(b,at+shift,stop,code))for shift in(-2,2))
                p=dict(kind=kind,at=prev,tag=at,body=body,text=name,end=next_,valueAt=number,scopeStart=scope,
                       scopeEnd=scopeEnd,shifted=shifted)
                C[kind]+=1
                C["shiftedExact"]+=shifted
                D=codes[code];D[kind]+=1
                if kind=="dimension":
                    s=tok.strip('"')
                    q=label_comparison(value,words.get(s,()))
                    if q is not None:
                        good,unit=q
                        p.update(keywordMatch=good,keywordUnit=unit)
                        C["keywordComparable"]+=1
                        C["keywordAgree"]+=good
                        C["keywordUnit:"+unit]+=good
                    w=pmi.get(s,())if cfg.get(i)==active and active is not None else ()
                    if len(w)==1:
                        subtype,scalar=next(iter(w))
                        good=abs(value-scalar)<=1e-9
                        exact=struct.pack("<d",value)==struct.pack("<d",scalar)
                        p.update(pmiMatch=good,pmiExact=exact,pmiType=subtype)
                        C["pmiComparable"]+=1
                        C["pmiMatch"]+=good
                        C["pmiExact"]+=exact
                spans.append(p)
                prev=next_
            else:
                tail=text(b,prev+16,stop)
                if tail and TOKEN.findall(tail[1])==tokens:
                    C["wholeRightSide"]+=1
                    if any(p["kind"]in ("dimension","property") for p in spans):
                        C["newWholeReferenceSide"]+=1
                        spans.append(dict(kind="footer",at=prev,text=prev+16,end=tail[0]))
            results.append(dict(file=h,stream=i,code=code,relation=record,spans=spans))
    return dict(counts=C,byCode=codes,rows=sorted(results,key=lambda r:(r["file"],r["stream"],r["relation"])))


if __name__=="__main__":
    mode=sys.argv[1]
    headers=json.load(open(sys.argv[2],encoding="utf-8"))[mode]
    output,root,maps=map(Path,sys.argv[3:6])
    W=witness(root,maps,{r["file"]for r in headers["rows"]})
    if mode=="original":
        result=compile_objects(original(root,maps),headers,W)
    else:
        with open(sys.argv[6],encoding="utf-8") as streams:
            result=compile_objects(net(streams),headers,W)
    output.write_text(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n")
    print(json.dumps(result["counts"],sort_keys=True))
