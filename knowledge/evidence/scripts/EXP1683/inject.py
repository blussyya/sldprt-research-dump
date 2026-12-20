"""Use the prior raw pointer reader with new owning-link guards."""
from pathlib import Path
import sys

s = Path(sys.argv[1]).read_text()
begin = s.index("    for(const n of g.nodes){\n        const v=n.values;")
end = s.index("    const out=[...uses.values()]", begin)
s = s[:begin] + r"""    function list(owner, head, type, forward, reverse, ownerField, tag) {
        if(!owner.values[head])return;
        bump(outcomes,tag+' candidate');
        const xs=chain(owner.values[head],type,forward,x=>x.values[ownerField]===owner.index);
        if(!xs||!xs.every((x,j)=>x.values[reverse]===(xs[j-1]?.index??0))){
            bump(outcomes,tag+' refuse');
            refusals.push([tag,owner.index,owner.values[head],xs?.length??0]);
            return;
        }
        control([[owner,head],...xs.flatMap(x=>by(x,[ownerField,forward,reverse]))]);
        witness(owner,head,xs[0].index,tag);
        for(const x of xs)for(const k of [ownerField,forward,reverse])witness(x,k,x.values[k],tag);
    }
    for(const n of g.nodes){
        const v=n.values;
        if(n.name==='SHELL'){
            list(n,'face','FACE','next','previous','shell','shellBackFaceChain');
            list(n,'front_face','FACE','next_front','previous_front','front_shell','shellFrontFaceChain');
            if(v.body===0&&v.region){
                bump(outcomes,'null direct shell owner candidate');
                const r=typed(v.region,'REGION'),b=r?typed(r.values.body,'BODY'):null;
                const rs=b?chain(b.values.region,'REGION','next',x=>x.values.body===b.index):null;
                if(r?.values.shell===n.index&&v.next===0&&rs?.includes(r)&&rs.every((x,j)=>x.values.previous===(rs[j-1]?.index??0))){
                    const a=[[n,'body'],[n,'region'],[n,'next'],[r,'shell']];
                    control(a);
                    for(const [x,k] of a)witness(x,k,x.values[k],'shellWithNullDirectOwner');
                }else {bump(outcomes,'null direct shell owner refuse');refusals.push(['shellWithNullDirectOwner',n.index,v.region,r?.values.shell??0]);}
            }
        }
        if(n.name==='BODY'){
            list(n,'edge','EDGE','next','previous','owner','bodyEdgeChain');
            list(n,'vertex','VERTEX','next','previous','owner','bodyVertexChain');
        }
    }
""" + s[end:]
sys.stdout.write(s)
