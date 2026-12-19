'use strict';

const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const zip=require('node:zlib'),{createHash}=require('node:crypto'),{execFileSync}=require('node:child_process');
const hash=b=>createHash('sha256').update(b).digest('hex');
const target5=new Set(['06b5063b','b32017f5','2693f32a','c292e7e2','d889c6fc']);
const pinControls=new Set(['118a3cb0','289756ce','629adcec','70477058','516a7dc5','afc71d14',
    '03afebf4','c613782b','300f9732','d0d61cde','2f121983','4803f393']);
const sort=(a,b)=>a-b,uid=xs=>[...new Set(xs)].sort(sort);
const cfgOf=n=>Number(n.match(/(?:^|\/)Config-(\d+)/)?.[1]??0);
const bodyType={1:'solid',2:'wire',3:'sheet',6:'general'};
const codec={inflateRaw:zip.inflateRawSync,inflate:zip.inflateSync};
function compoundNames(raw,entries){
    const u=at=>raw.readUInt32LE(at),sectorSize=2**raw.readUInt16LE(30);
    const terminal=0xfffffffe,empty=0xffffffff,sector=n=>(n+1)*sectorSize;
    const words=(at,n)=>Array.from({length:n},(_,i)=>u(at+4*i));
    const ids=words(76,109);
    for(let i=0,n=u(68);i<u(72);i++){
        const start=sector(n);
        ids.push(...words(start,sectorSize/4-1));
        n=u(start+sectorSize-4);
    }
    const fat=ids.filter(x=>x!==empty).flatMap(n=>words(sector(n),sectorSize/4));
    const seen=new Set(),table=[];
    let nextEntry=0;
    for(let n=u(48);n!==terminal;n=fat[n]){
        assert(n<fat.length&&!seen.has(n));
        seen.add(n);
        const base=sector(n);
        for(let p=base;p<base+sectorSize;p+=128){
            const type=raw[p+66];
            if(!type){table.push(null);continue;}
            const e=entries[nextEntry++];
            assert(e&&e.type===type&&e.start===u(p+116));
            assert.equal(raw.toString('utf16le',p,p+raw.readUInt16LE(p+64)-2),e.name);
            table.push({e,left:u(p+68),right:u(p+72),child:u(p+76),parent:null});
        }
    }
    assert.equal(nextEntry,entries.length);
    const visited=new Set(),root=table.find(q=>q?.e.type===5);
    assert(root);
    const pending=[[root.child,root]];
    while(pending.length){
        const [i,parent]=pending.pop();
        if(i===empty)continue;
        assert(table[i]&&!visited.has(i));
        visited.add(i);
        const q=table[i];q.parent=parent;
        pending.push([q.left,parent],[q.right,parent]);
        if(q.e.type===1)pending.push([q.child,q]);
    }
    return table.filter(Boolean).map(q=>{
        const e=q.e;
        const parent=q.parent?.e.name??'';
        if(e.type===2&&e.name==='LocalBodies'&&/^Config-\d+-FeatureBodies$/.test(parent))
            return {name:parent+'/LocalBodies',e,compoundParent:true};
        return {name:e.name,e,compoundParent:false};
    });
}
function library(reader,evidence){
    const use=n=>require(path.resolve(reader,'src',n));
    const P=use('parasolid/partition'),X=use('parasolid/xt'),O=use('container/ole'),M=use('container/modern'),
        H=use('container/history'),B=use('brep/native'),T=use('parasolid/topology');
    const {delta}=require(path.join(path.resolve(evidence),'EXP659/delta_with_forks.cjs'));
    const historyLabels=new Set(['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID','BODY_IN_LIGHTWEIGHT_PERM']);
    function archive(raw){
        const ole=M.isOLE2(raw)?O.read(raw):null;
        const entries=ole?ole.entries:M.readDirectory(raw);
        if(!entries)return null;
        const inventory=ole?compoundNames(raw,entries):entries.map(e=>({name:e.name,e}));
        const names=inventory.map(q=>q.name),by=new Map(inventory.map(q=>[q.name,q.e]));
        const req=/^(?:Contents\/)?(?:History|CMgrHdr2|CMgr|Header2|ModelStamps|Partition|Config-\d+-(?:Partition|GhostPartition|ModelHeader|FeatureBodies\/LocalBodies))$/i;
        function read(n){
            assert(req.test(n));
            const e=by.get(n);
            if(!e)return null;
            if(ole)return Buffer.from(ole.stream(e));
            assert(e.size<=128*1024*1024);
            const b=zip.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
            assert.equal(b.length,e.size);assert.equal(M.crc32(b),e.crc);
            return b;
        }
        const exact=label=>names.find(n=>new RegExp('^(?:Contents/)?'+label+'$','i').test(n));
        const history=H.saved(names,read);
        const code=history.version??history.history.at(-1)?.version??null;
        return {ole:Boolean(ole),names,by,read,exact,code,
            compoundLocalScopes:inventory.filter(q=>q.compoundParent).map(q=>cfgOf(q.name)),
            hasDisplayStream:entries.some(e=>/(?:^|\/)DisplayLists(?:__ZLB|__Zip)?$/i.test(e.name)),
            writer:M.displayListsVersion(Object.fromEntries(names.map(n=>[n,null])))};
    }
    function select(A,metadata){
        const Pnames=A.names.filter(n=>/^(?:Contents\/)?(?:Config-\d+-)?Partition$/i.test(n));
        const local=A.names.filter(n=>/^(?:Contents\/)?Config-\d+-FeatureBodies\/LocalBodies$/i.test(n));
        const ids=uid(Pnames.concat(local).map(cfgOf));
        const h=A.exact('Header2'),shared=h?A.read(h):null;
        const matching=uid(A.names.filter(n=>/^(?:Contents\/)?Config-\d+-ModelHeader$/i.test(n))
            .filter(n=>shared&&shared.equals(A.read(n))).map(cfgOf));
        const m=A.exact('ModelStamps'),MS=m?A.read(m):null,stamp=MS?.length===12?MS.readUInt32LE(4):null;
        const stamps=stamp?(metadata?.header??[]).filter(x=>x.stamp===stamp).map(x=>x.id):[];
        const active=(metadata?.header??[]).filter(q=>q.flag===1).map(q=>q.id);
        const cmgrFirst=metadata?.managerIds?.[0]??null;
        const signals=[active.length===1?active[0]:null,matching.length===1?matching[0]:null];
        if(stamps.length===1)signals.push(stamps[0]);
        if(active.length===1&&(cmgrFirst!==null&&cmgrFirst!==active[0]||!metadata?.headerAndManagerNamesAgree&&metadata?.managerIds))
            signals.push(cmgrFirst);
        const unique=uid(signals.filter(x=>x!==null&&x!==undefined));
        let selected=null,why='unresolved';
        if(unique.length>1)why='conflict';
        else if(unique.length===1){
            if(ids.includes(unique[0])){
                selected=unique[0];
                why=active.length===1&&matching.length===1?'flag-and-header':active.length===1?'flag':
                    matching.length===1?'header':'stamp';
            }else why='named-config-no-body-stream';
        } else if(ids.length===1&&(metadata?.managerIds?.length??0)<=1){
            selected=ids[0];why='only-native-config';
        }
        return {ids,selected,why,matching,active,stamps,cmgrFirst,headerCount:metadata?.header?.length??null,
            managerCount:metadata?.managerIds?.length??null,managerRosterAgrees:metadata?.headerAndManagerNamesAgree??null,
            stampCompared:stamp!==null};
    }
    function embedded(b){
        const chunks=[];
        if(!b)return chunks;
        const G=Buffer.from(P.GUID);
        for(let p=b.indexOf(G);p>=4;p=b.indexOf(G,p+1)){
            const z=p+b.readUInt32LE(p-4);
            if(z>b.length)continue;
            const chain=P.sections(b.subarray(0,z),p-4,codec);
            if(!chain.error&&chain.out.length===1&&['partition','plain'].includes(chain.out[0].kind))
                chunks.push({tag:p-4,s:chain.out[0]});
        }
        return chunks;
    }
    const txt=x=>Array.isArray(x)?x.join(''):x;
    function bodies(parsed){
        if(!parsed||parsed.error)return [];
        const N=new Map(parsed.nodes.map(n=>[n.index,n])),A=new Map();
        const get=i=>A.get(i)??A.set(i,{}).get(i);
        const attr=(i,l,fields)=>{
            const a=get(i),q=a[l]??=[];
            q.push(fields[0]);
        };
        for(const n of parsed.nodes){
            if(n.type!==81||N.get(n.values.owner)?.type!==12)continue;
            const name=txt(N.get(N.get(n.values.definition)?.values.identifier)?.values.string);
            if(!historyLabels.has(name))continue;
            const fields=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
            if(fields.length===1)attr(n.values.owner,name,fields);
        }
        const faceOwner=new Map();
        for(const f of parsed.nodes)if(f.type===14){
            const b=N.get(f.values.shell)?.values.body??N.get(f.values.front_shell)?.values.body;
            faceOwner.set(b,(faceOwner.get(b)??0)+1);
        }
        const single=(a,k)=>{
            const v=uid(a?.[k]??[]);
            return v.length===1?v[0]:v.length?null:undefined;
        };
        return parsed.nodes.filter(n=>n.type===12).map(n=>{
            const a=A.get(n.index);
            return {ptr:n.index,type:bodyType[n.values.body_type]??'other',faces:faceOwner.get(n.index)??0,
                atom:single(a,'ATOM_ID_2001')??null,
                modifier:single(a,'LAST_BODY_MODIFYING_FEATURE_ID')??null,
                member:single(a,'BODY_IN_LIGHTWEIGHT_PERM')??null,
                ambiguousMember:single(a,'BODY_IN_LIGHTWEIGHT_PERM')===null};
        });
    }
    function sourceRows(A,sel,replay){
        const out=new Map();
        for(const cfg of sel.ids){
            const partition=A.names.find(n=>/^(?:Contents\/)?(?:Config-\d+-)?Partition$/i.test(n)&&cfgOf(n)===cfg);
            const local=A.names.find(n=>/^(?:Contents\/)?Config-\d+-FeatureBodies\/LocalBodies$/i.test(n)&&cfgOf(n)===cfg);
            const ghost=A.names.find(n=>/^(?:Contents\/)?Config-\d+-GhostPartition$/i.test(n)&&cfgOf(n)===cfg);
            const N={cfg,primary:[],local:[],ghost:[],history:{checkedMain:0,checkedFork:0,rejected:0},
                earlierAtoms:new Set(),forkAtoms:new Set(),previousLiveSets:new Set(),spaces:{}};
            function allSections(name,kind){
                if(!name)return;
                const data=A.read(name);
                const chain=kind==='local'?embedded(data).map(x=>x.s):P.sections(data,0,codec).out;
                const taken=[];
                for(const [i,q]of chain.entries()){
                    if(q.kind!=='partition'&&!(kind==='local'&&q.kind==='plain'))continue;
                    const bytes=Buffer.from(q.body),parsed=X.parse(bytes,true);
                    if(parsed.error){taken.push({idx:i,notReadable:true});continue;}
                    const rows=bodies(parsed);
                    const flag=kind==='local'&&q.start>=10?data.readUInt32LE(q.start-10):null;
                    const e={idx:i,parsed,rows,flag};
                    taken.push(e);
                    if(replay&&chain[i+1]?.kind==='deltas'&&(kind==='primary'||kind==='ghost')){
                        const cache=[];
                        const call=delta(Buffer.from(chain[i+1].body),{bytes,parsed},X,(g,live)=>{
                            const all=bodies({nodes:[...live.values()]});
                            const groups=all.filter(x=>x.atom!==null&&x.faces>0);
                            const atoms=uid(groups.map(x=>x.atom));
                            cache.push({id:g.id,fork:g.header[4]!==0,atoms,
                                live:uid(groups.filter(x=>x.member!==0).map(x=>x.atom))});
                        });
                        if(call.error||Object.keys(call.mismatch??{}).length){N.history.rejected++;continue;}
                        for(const v of cache){
                            if(v.fork){N.history.checkedFork++;v.atoms.forEach(x=>N.forkAtoms.add(x));}
                            else{N.history.checkedMain++;v.atoms.forEach(x=>N.earlierAtoms.add(x));
                                N.previousLiveSets.add(v.live.join(':'));}
                        }
                    }
                }
                N[kind]=taken;
            }
            allSections(partition,'primary');allSections(local,'local');allSections(ghost,'ghost');
            out.set(cfg,N);
        }
        return out;
    }
    function graphSections(N,form){
        const sources=[...(N.primary.slice(0,1).map(x=>['primary',x])),...N.local.map(x=>['local',x])];
        let indexOff=0;
        const parts=[],hidden=[];
        for(const [origin,x] of sources){
            if(!x.parsed)continue;
            for(const b of x.rows){
                const reject=form==='all'?false:form==='explicit'?b.member!==1:b.member===0;
                if(reject)hidden.push(b.ptr+indexOff);
            }
            parts.push(x.parsed);
            indexOff+=x.parsed.nodes.reduce((m,n)=>Math.max(m,n.index),0);
        }
        if(!parts.length)return null;
        const both=parts.length>1?P.merge(parts):parts[0];
        const parsed={...both,hidden};
        try {return {M:B.build(parsed),parsed};}catch{return null;}
    }
    return {archive,select,sourceRows,graphSections,bodies,T};
}
function scopes(roots,R,evidence){
    const old=JSON.parse(fs.readFileSync(path.resolve(evidence,'EXP169/counts.json'))).noFaces;
    const nofaces=new Set(old.map(r=>r[0])),parts=new Map();
    for(const root of roots)for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
        if(!/\.sldprt$/i.test(rel)||rel.split(path.sep).includes('not-a-part'))continue;
        const f=path.join(root,rel),raw=fs.readFileSync(f),sha=hash(raw);
        if(parts.has(sha))continue;
        const a=R.archive(raw);
        if(!a)continue;
        parts.set(sha,{f,sha,short:sha.slice(0,8),a});
    }
    const target=[...parts.values()].filter(r=>nofaces.has(r.short));
    assert.equal(new Set(target.map(r=>r.short)).size,19);
    const targetCodes=new Set(target.map(r=>r.a.code));
    const controls=[...parts.values()].filter(r=>pinControls.has(r.short)&&!nofaces.has(r.short));
    const chosen=new Set(controls.map(r=>r.sha));
    for(const code of targetCodes){
        const avail=[...parts.values()].filter(r=>r.a.code===code&&r.a.hasDisplayStream&&!nofaces.has(r.short)&&!chosen.has(r.sha))
            .sort((a,b)=>a.sha.localeCompare(b.sha)).slice(0,3);
        for(const r of avail){chosen.add(r.sha);controls.push(r);}
    }
    return {target,controls};
}
function inspect(reader,evidence,roots){
    const A=library(reader,evidence),{target,controls}=scopes(roots,A,evidence);
    const bySHA=[...target,...controls].sort((a,b)=>a.sha.localeCompare(b.sha));
    const json={};
    for(const r of bySHA){
        const r0=l=>{const n=r.a.exact(l);return n?r.a.read(n).toString('base64'):null;};
        json[r.sha]={code:r.a.code,cmgr:r0('CMgr'),header:r0('CMgrHdr2')};
    }
    const C=JSON.parse(execFileSync('python',['-B',path.join(__dirname,'check_cmgr_rows.py'),evidence],
        {input:JSON.stringify(json),maxBuffer:64*1024*1024}));
    const proof=[];
    for(const r of bySHA){
        const cmgr=C[r.sha],selection=A.select(r.a,cmgr),noFaces=target.includes(r);
        const maps=A.sourceRows(r.a,selection,noFaces||pinControls.has(r.short));
        const packed=[];
        for(const cfg of maps.values()){
            const summary=e=>e.map(x=>x.notReadable?{section:x.idx,notReadable:true}:
                {section:x.idx,flag:x.flag,bodies:x.rows});
            const localBodies=cfg.local.flatMap(x=>x.rows??[]),primary=cfg.primary[0]?.rows??[];
            const all0=primary.concat(localBodies),live=all0.filter(q=>q.member!==0&&q.faces>0);
            const headAtoms=uid(live.flatMap(x=>x.atom===null?[]:[x.atom]));
            const other=uid([...cfg.earlierAtoms]).filter(q=>!headAtoms.includes(q));
            const extraGhost=uid(cfg.ghost.flatMap(q=>(q.rows??[]).flatMap(x=>x.atom===null?[]:[x.atom])))
                .filter(q=>!headAtoms.includes(q));
            const variants={};
            for(const variant of ['native','all','explicit']){
                const x=A.graphSections(cfg,variant);
                variants[variant]=x?{faces:x.M.faces.length,bodies:x.M.bodies.length,
                    types:x.M.bodies.map(b=>b.type).sort()}:null;
            }
            packed.push({cfg:cfg.cfg,primary:summary(cfg.primary),local:summary(cfg.local),ghost:summary(cfg.ghost),
                liveAtoms:headAtoms,earlierOnlyAtoms:other,ghostOnlyAtoms:extraGhost,
                history:{...cfg.history,distinctEarlierLiveSets:cfg.previousLiveSets.size},
                nativeMemberBodies:live.filter(x=>x.member===1).length,nativeUnmarkedBodies:live.filter(x=>x.member===null).length,
                nativeExcludedBodies:all0.filter(x=>x.member===0&&x.faces>0).length,variants});
        }
        proof.push({sha:r.sha,saveCode:r.a.code,writer:r.a.writer,archive:r.a.ole?'ole':'indexed',
            cohort:noFaces?(target5.has(r.short)?'exp160':'additional-exp750'):'control',
            priorPinned:pinControls.has(r.short),compoundLocalScopes:r.a.compoundLocalScopes,selection,configurations:packed});
    }
    return proof;
}
module.exports={library,scopes,hash};
if(require.main===module){
    const [reader,evidence,...roots]=process.argv.slice(2);
    console.log(JSON.stringify(inspect(reader,evidence,roots),null,2));
}
