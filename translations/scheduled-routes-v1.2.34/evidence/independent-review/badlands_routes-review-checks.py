from pathlib import Path
import ast,base64,datetime,hashlib,json,re,struct,sys,urllib.request,zipfile
ROOT=Path.cwd(); W=ROOT/'work/morning-2026-12-07'; P=W/'badlands_routes'; O=W/'independent-review'; R=ROOT/'work/Myanmar-Forever-v1.2.34'
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
tsha=lambda t:hashlib.sha256(t.encode('utf8')).hexdigest() if t is not None else None
write=lambda n,d:(O/n).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
F=['title','detail','objective','progress','complete']; sel=read(W/'selection.json'); rows=sel['groups']['badlands_routes']; ids=[str(x['id']) for x in rows]
frozen=read(P/'frozen-artifact-hashes.json');before={n:sha(P/n) for n in frozen['sha256']};assert before==frozen['sha256']; original=read(P/'english-sources.json'); edited=read(P/'edited.json'); audit={str(x['id']):x for x in read(P/'review-audit.json')}; prov=read(P/'comparison-provenance.json');bounds=read(P/'source-boundaries.json'); rootmeta=read(W/'current-primary-own-id-metadata.json')['records'];metadata=read(W/'metadata.json')
sys.path.insert(0,str(R/'tools')); import build_release as b
from fetch_quest_sources import parse_wowhead,clean
from audit_coverage import load_ua
catalog=ROOT/'work/upstream/1.2.1/UA_Forever/entries/forever/cliend_db/quests.lua';ua,_=load_ua(catalog);up=read(W/'upstream-reference.json');assert sha(catalog)==up['catalogSHA256']
package=ROOT/'work/upstream/UA_Forever-1.2.1.zip';assert sha(package)==up['assetSHA256']
with zipfile.ZipFile(package) as z:
 member=next(n for n in z.namelist() if n.endswith('entries/forever/cliend_db/quests.lua'));assert hashlib.sha256(z.read(member)).hexdigest()==up['catalogSHA256']
req=urllib.request.Request('https://api.github.com/repos/sysrover/UA_Forever/releases/latest',headers={'User-Agent':'MyanmarForever-independent-review','Cache-Control':'no-cache'})
with urllib.request.urlopen(req,timeout=30) as response: latest=json.load(response)
assert latest['tag_name']==up['version'] and latest['published_at']==up['publishedAtUTC'];a=next(x for x in latest['assets'] if x['name']=='UA_Forever-1.2.1.zip');assert a['digest']=='sha256:'+up['assetSHA256']
req=urllib.request.Request('https://api.github.com/repos/sysrover/UA_Forever/git/ref/tags/'+up['version'],headers={'User-Agent':'MyanmarForever-independent-review','Cache-Control':'no-cache'})
with urllib.request.urlopen(req,timeout=30) as response:tag=json.load(response)
obj=tag['object']
while obj['type']=='tag':
 req=urllib.request.Request(obj['url'],headers={'User-Agent':'MyanmarForever-independent-review'})
 with urllib.request.urlopen(req,timeout=30) as response:obj=json.load(response)['object']
assert obj['sha']==up['commit'];write('badlands_routes-review-upstream.json',{'checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'result':'PASS','latest':latest,'tagReference':tag,'resolvedCommit':obj['sha'],'packageSHA256':sha(package),'catalogSHA256':sha(catalog)})
toc=Path('C:/Program Files (x86)/World of Warcraft/_forever_/Interface/AddOns/QuestieDB/QuestieDB_Forever.toc');mr=read(W/'metadata-reference.json');assert sha(toc)==mr['tocSHA256']
tree=ast.parse((ROOT/'work/skyborne/decode_questie.py').read_text(encoding='utf-8-sig'));fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='decode');scope={'base64':base64,'struct':struct};exec(compile(ast.Module(body=[fn],type_ignores=[]),'<independent installed decoder>','exec'),scope)
installed={}
for line in toc.read_text(encoding='utf-8-sig').splitlines():
 m=re.match(r'## X-Quest-(\d+)-(\w+): (.+)',line)
 if m:q,k,v=m.groups();installed.setdefault(q,{})[k]=scope['decode'](v)
installed=json.loads(json.dumps(installed))
for q,r in installed.items():
 if isinstance(r.get('S'),list):r['S']={str(i+1):v for i,v in enumerate(r['S'])}
assert installed==metadata and len(installed)==6098
fresh=O/'badlands_routes-review-sources';fetched=read(fresh/'fetched.json');records={};dec=json.JSONDecoder();nulls=[];freshChanges=[]
for row in rows:
 q=str(row['id']);path=P/(q+'-wowhead.html'); raw=path.read_text(encoding='utf8'); rawnew=(fresh/path.name).read_text(encoding='utf8');en=original[q]['english'];assert parse_wowhead(raw)==en==parse_wowhead(rawnew)==fetched[q]['references']['wowhead']['english'];assert sha(fresh/path.name)==fetched[q]['references']['wowhead']['sha256'];assert sha(path)==original[q]['sourceHTMLSHA256']==bounds[q]['sourceHTMLSHA256']
 assert not re.search(r'This quest is no longer available|<NYI>|REUSE ME',raw,re.I)
 own=[dec.raw_decode(raw[m.end():])[0] for m in re.finditer(r'\$\.extend\(g_quests\['+q+r'\],\s*',raw)];assert own and all(x==own[0] for x in own);ownnew=[dec.raw_decode(rawnew[m.end():])[0] for m in re.finditer(r'\$\.extend\(g_quests\['+q+r'\],\s*',rawnew)];assert ownnew==own
 gathers=[]
 for m in re.finditer(r'WH\.Gatherer\.addData\(\s*5\s*,\s*\d+\s*,\s*',raw):
  table=dec.raw_decode(raw[m.end():])[0]
  if q in table:gathers.append(table[q])
 assert gathers and all(x==gathers[0] for x in gathers);assert own[0]==bounds[q]['ownQuest']==rootmeta[q]['ownQuest'];assert gathers[0]==bounds[q]['ownGatherer']==rootmeta[q]['ownGatherer'];assert own[0]['id']==int(q) and own[0]['name']==gathers[0]['name_enus']==en['title'];assert own[0]['side']==gathers[0]['_side'];assert row['installedRecord']==installed[q] and bounds[q]['installedS']==installed[q]['S'];assert row['uaVariants']==ua[int(q)]==bounds[q]['allUAVariants']
 tables=[clean(m[0]) for m in re.finditer(r'<table\s+class="(?:icon-list|icontab[^"]*)"[^>]*>.*?</table>',raw,re.S)]
 norm=lambda x:re.sub(r'\s*([()])\s*',r'\1',re.sub(r'\s+',' ',x).strip())
 assert list(map(norm,tables))==list(map(norm,bounds[q]['actualTables'])),(q,'actualTables')
 structures={}
 for f in F:
  t=en[f];my=edited[q][f];frec=audit[q]['fields'][f];pr=prov['fields'][q][f];assert frec['englishSHA256']==pr['englishSHA256']==tsha(t)
  for key in ['myanmarSHA256','editedSHA256','finalEditedSHA256']:assert frec[key]==tsha(my),(q,f,key)
  assert pr['editedSHA256']==tsha(my)
  if t is None:nulls.append([int(q),f]);assert my is None
  if my:
   assert len(t.split('\n\n'))==len(my.split('\n\n')),(q,f,'paragraphs')
   assert b.TOKENS.findall(t)==b.TOKENS.findall(my),(q,f,'markers')
   assert re.findall(r'\d+',t)==re.findall(r'\d+',my),(q,f,'digits')
  structures[f]={'englishSHA256':tsha(t),'reviewedMyanmarSHA256':tsha(my),'paragraphs':len(t.split('\n\n')) if t else 0,'markers':b.TOKENS.findall(t or ''),'digits':re.findall(r'\d+',t or '')}
 if sha(path)!=sha(fresh/path.name):freshChanges.append(int(q))
 records[q]={'sourceHTMLSHA256':sha(path),'independentFetchedHTMLSHA256':sha(fresh/path.name),'ownQuest':own[0],'ownGatherer':gathers[0],'installedSummary':installed[q]['S'],'providedItemS11':installed[q]['S'].get('11'),'actualTables':tables,'UAEnglishAliases':sorted({x['en'] for x in ua[int(q)]}),'UAFieldStates':[{f:x.get(f) is not None for f in F} for x in ua[int(q)]],'fieldHashes':structures}
assert len(nulls)==5
held=read(P/'held-fields.json')[0];assert edited['97821']['complete'] is None;assert held['sourceEnglish']==original['97821']['english']['complete'];assert tsha(held['reviewedMyanmarProposal'])==held['reviewedMyanmarProposalSHA256'];assert held['reviewedMyanmarProposal']==read(P/'held-completion-reviewed-proposal.json')['reviewedMyanmarProposal']
for endpoint,name,react in [('269577','Dorgaron',[1,-1]),('269647',"Mus'hale",[None,1])]:
 raw=(P/(endpoint+'-npc-wowhead.html')).read_text(encoding='utf8');m=re.search(r'\$\.extend\(g_npcs\['+endpoint+r'\],\s*',raw);npc=dec.raw_decode(raw[m.end():])[0];assert npc['id']==int(endpoint) and npc['name']==name and npc['react']==react
# Run the actual validator, changing only its terminal report path.
p=W/'verify_workers.py'; source=p.read_text(encoding='utf8');old='(W/filename if len(groups)==3 else W/groups[0]/filename).write_text';new="(W/'independent-review'/'badlands_routes-review-raw.json').write_text";assert source.count(old)==1;sys.argv=[str(p),'badlands_routes'];exec(compile(source.replace(old,new,1),str(p),'exec'),{'__file__':str(p),'__name__':'__main__'})
# Run author's genuine 89 controls with the sole output writer redirected to owned review receipts.
p=P/'check_owned_contracts.py'; source2=p.read_text(encoding='utf8');old2="def write(n,v):(D/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\\n',encoding='utf-8',newline='\\n')";new2="def write(n,v):(W/'independent-review'/('badlands_routes-review-contract-'+n)).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\\n',encoding='utf-8',newline='\\n')";assert source2.count(old2)==1;exec(compile(source2.replace(old2,new2,1),str(p),'exec'),{'__file__':str(p),'__name__':'__main__'})
contracts=read(O/'badlands_routes-review-contract-owned-contract-check-receipt.json');assert len(contracts['negativeCases'])==89
# Independently account every genuine call and field, with no unused or duplicate output slot.
seen=set();calls=[]
for batch in prov['batchFiles']:
 rq=read(P/batch['requestFile']);rs=read(P/batch['responseFile'])['structuredContent'];indexes=read(P/batch['indexFile']);outs=rs['translations'][0]['translations'];assert len(rq['text'])==len(indexes)==len(outs)==batch['textCount'];assert rq['targetLangs']==['MY'] and 'sourceLang' not in rq;assert sum(map(len,rq['text']))==batch['characters']<5000
 for key in ['request','response','index']:assert sha(P/batch[key+'File'])==batch[key+'SHA256']
 for i,(en,ix,out) in enumerate(zip(rq['text'],indexes,outs)):
  q=str(ix['id']);f=ix['field'];pr=prov['fields'][q][f];assert en==ix['text']==original[q]['english'][f];assert pr['rawDeepLRequestFile']==batch['requestFile'] and pr['rawDeepLResponseFile']==batch['responseFile'] and pr['rawDeepLIndexFile']==batch['indexFile'];assert pr['requestIndex']==pr['responseIndex']==i and pr['responseTargetIndex']==0;assert pr['englishSHA256']==tsha(en) and pr['rawDeepLSHA256']==tsha(out['text']);assert (q,f) not in seen;seen.add((q,f))
 calls.append({'requestFile':batch['requestFile'],'responseFile':batch['responseFile'],'indexFile':batch['indexFile'],'fieldCount':len(indexes),'characters':batch['characters'],'requestSHA256':batch['requestSHA256'],'responseSHA256':batch['responseSHA256'],'indexSHA256':batch['indexSHA256'],'sourceLang':'auto-detected','targetLangs':rq['targetLangs']})
assert len(calls)==5 and len(seen)==80
maint=read(W/'maintained-pronunciations.json');pn=read(P/'pronunciations.json');same=[]
for term,pron in pn.items():
 if term in maint:assert maint[term]==pron,(term,'maintained spelling');same.append(term)
after={n:sha(P/n) for n in frozen['sha256']};assert before==after==frozen['sha256']
out={'result':'PASS','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'partition':'badlands_routes','frozenBefore':before,'frozenAfter':after,'manifestSHA256':sha(P/'frozen-artifact-hashes.json'),'allFrozenUnchanged':True,'frozenFiles':len(before),'rootValidatorSHA256':sha(W/'verify_workers.py'),'rootValidatorOnlyChange':'Terminal report destination redirected to independent-review/badlands_routes-review-raw.json; every validation line preserved.','authorContractValidatorSHA256':sha(P/'check_owned_contracts.py'),'contractOnlyChange':'Writer redirected to independent-review/badlands_routes-review-contract-* receipts; every check and bad-control preserved.','negativeControls':89,'installedTOCSHA256':sha(toc),'decodedInstalledRecords':len(installed),'independentFreshFetch':'Repository fetch_quest_sources.py explicit --output --metadata --ids for all 17; 60.tools403 all17; primary all80 fields equal frozen originals.','freshHTMLByteChanges':freshChanges,'sourceRecords':records,'DeepLCalls':calls,'sourceFields':len(seen),'enabledFields':79,'fieldSlots':85,'unavailableSlots':nulls,'heldCompletion':{'id':97821,'field':'complete','englishSHA256':held['englishSHA256'],'proposalSHA256':held['reviewedMyanmarProposalSHA256'],'decision':'Full hold preserved; no supported faction/NPC selector; independent own NPC pages confirm endpoints.'},'exactMaintainedPronunciationsChecked':len(same),'upstream':up,'upstreamFreshReceipt':'badlands_routes-review-upstream.json','fieldAuditAliasesChecked':85,'pending':['Native Myanmar proofreading','New pronunciation approval','Current live Forever verification, especially97821completion','Controller hardware verification']}
write('badlands_routes-review-checks.json',out)
print(json.dumps({'result':'PASS','frozenFiles':len(before),'sourceFields':80,'enabledFields':79,'unavailableSlots':len(nulls),'DeepLCalls':5,'negativeControls':89,'freshHTMLByteChanges':freshChanges,'rootBroadFlagRows':len(read(W/'maintained-identity-screen.json')['partitions']['badlands_routes']),'rootBroadFlagTerms':sum(len(x['missingMaintainedEnglishMatches']) for x in read(W/'maintained-identity-screen.json')['partitions']['badlands_routes'])},ensure_ascii=False))
