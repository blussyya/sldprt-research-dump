'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),{createHash}=require('node:crypto');
const [R,S,ORI,NET,PROOF]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const proof=new Map(JSON.parse(fs.readFileSync(PROOF)).rows.filter(r=>['only-native-config','header','unresolved'].includes(r.sel.why)||r.h.startsWith('06b5063b')).map(r=>[r.h,r]));
const safe=/^(?:Contents\/)?(?:CMgrHdr2|CMgr|Header2|ModelStamps|Partition|Default|Config-\d+(?:-Body|-ModelHeader|-Partition|-FeatureBodies\/LocalBodies)?)$/i;
for(const [group,root] of [['original',ORI],['net',NET]])for(const f of fs.readdirSync(root,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
    const raw=fs.readFileSync(path.join(root,f)),h=createHash('sha256').update(raw).digest('hex'),q=proof.get(h);
    if(!q||q.group!==group)continue;
    proof.delete(h);
    const A=L.archive(raw),names=A.names.filter(n=>safe.test(n)),code=A.code;
    const checked={h,group,code,prior:q.sel,expected:q.native?.faces??null,names,
         cmgr:null,hdr:null,stamps:null,configuration:null};
    for(const key of ['CMgr','CMgrHdr2','ModelStamps']){
       const n=A.exact(key);
       if(n){assert(safe.test(n));checked[{CMgr:'cmgr',CMgrHdr2:'hdr',ModelStamps:'stamps'}[key]]=A.read(n).toString('base64');}
    }
    if(q.sel.selected!==null){
       const s=L.sourceRows({...A,names,read(key){assert(safe.test(key));return A.read(key);}},
              {ids:[q.sel.selected]},false).get(q.sel.selected);
       const r=L.graphSections(s,'native');
       assert(r&&r.M.faces.length===q.native.faces);
       const seal=p=>[p.parsed?.terminated??false,p.parsed?.consumed===p.parsed?.total,p.rows?.length??null];
       checked.configuration={primary:s.primary.map(seal),local:s.local.map(seal),faces:r.M.faces.length,
            checks:L.T.topology(r.parsed).checks,errors:L.T.topology(r.parsed).errors.length};
    }
    console.log(JSON.stringify(checked));
}
assert(!proof.size);

