from pathlib import Path
import ast,datetime,difflib,hashlib,importlib.util,json,re,subprocess,sys
from lupa.lua51 import LuaRuntime,LuaError
P=Path(__file__).resolve().parents[3];W=P/'work/morning-2026-12-08';R=P/'work/Myanmar-Forever-v1.2.36';B=P/'work/Myanmar-Forever-v1.2.35';OUT=W/'independent-review/ring-branch-test-review.json'
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
textsha=lambda t:hashlib.sha256(t.encode('utf8')).hexdigest()
correction=read(W/'ring-branch-test-correction.json');old=correction['oldAssertion'];new=correction['newAssertion']
oldfile=W/'release-tests-initial-failed.lua';current=R/'tools/release_tests.lua';suitefile=W/'release-v1.2.36-tests.lua';initialsuite=W/'release-v1.2.36-tests-initial-failed.lua';baseline=B/'tools/release_tests.lua'
oldtext=oldfile.read_text(encoding='utf8');newtext=current.read_text(encoding='utf8');base=baseline.read_text(encoding='utf8');suite=suitefile.read_text(encoding='utf8')
assert oldtext.count(old)==1 and newtext==oldtext.replace(old,new)
assert initialsuite.read_text(encoding='utf8').replace(old,new)==suite
assert oldtext.startswith(base) and newtext.startswith(base) and newtext[len(base):]==suite
assert textsha(base)==correction['baselineNormalizedSHA256']=='44927452bd6b08571628c19e1c186ad9508b6a74bb040074d923177bb72e08d2'
assert sha(oldfile)==correction['beforeLuaSourceSHA256']=='d8dd0c6398efb624394e08701ba7e29f4611480a3e85356ac1ff0ca0537a032a'
assert sha(current)==correction['afterLuaSourceSHA256']=='8364c616b053894476d011033f752ef841a5d82562d323a550b57368fa8034de'
receipt=read(W/'new-routing-test-source.json');assert receipt['newSourceSHA256']==sha(current) and receipt['newSuiteSHA256']==sha(suitefile) and receipt['priorNormalizedSHA256']==textsha(base)
generator=W/'add_tests.py';tree=ast.parse(generator.read_text(encoding='utf8'));stop=next(i for i,n in enumerate(tree.body) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='p' for t in n.targets));ns={'__file__':str(generator),'__name__':'independent_readonly_generator'}
exec(compile(ast.Module(body=tree.body[:stop],type_ignores=[]),str(generator),'exec'),ns)
assert ns['suite']==suite and generator.read_text(encoding='utf8').count(new)==1 and old not in generator.read_text(encoding='utf8')
freeze=read(W/'build-input-freeze-initial-failed.json');frozen_sources={n:h for n,h in freeze['sourceSHA256'].items() if n!='tools/release_tests.lua'}
for n,h in frozen_sources.items():assert sha(R/n)==h,(n,'Initial-failed source freeze mismatch')
authors=read(W/'frozen-author-manifests.json');author_hashes={};candidate_hashes={};protected={}
for group,ev in authors['partitions'].items():
 assert sha(W/group/'frozen-artifact-hashes.json')==ev['manifestSHA256']
 assert read(W/group/'frozen-artifact-hashes.json')['sha256']==ev['sha256']
 for n,h in ev['sha256'].items():
  p=W/group/n;assert sha(p)==h,(group,n,'Author changed');author_hashes[f'{group}/{n}']=h;protected[str(p)]=h
 p=W/group/'frozen-artifact-hashes.json';protected[str(p)]=sha(p)
 review=read(W/'independent-review'/f'{group}-correction-review.json');assert review['result']=='PASS'
 expected=review['candidateHashesAfter'];assert len(expected)==5
 for n,h in expected.items():
  p=W/'root-reviewed'/group/n;assert sha(p)==h,(group,n,'Candidate changed');assert sha(W/'candidate-history/root-reviewed'/group/n)==h
  candidate_hashes[f'{group}/{n}']=h;protected[str(p)]=h
assert len(author_hashes)==198 and len(candidate_hashes)==15
pyreceipt=read(W/'tested-python-source-hashes.json');assert pyreceipt['pythonTests']==42 and pyreceipt['result']=='PASS'
for n,h in pyreceipt['sourceFiles'].items():assert sha(R/n)==h;protected[str(R/n)]=h
pylog=(W/'python-tests.log').read_text(encoding='utf8');assert 'Ran 42 tests' in pylog and pylog.rstrip().endswith('OK')
basefiles=[n for n in subprocess.run(['git','ls-files','-z','--','Myanmar_Forever_NorthshireTest'],cwd=B,capture_output=True,check=True).stdout.decode().split('\0') if n]
assert len(basefiles)==freeze['BASEFilesPreserved']==176
for n in basefiles:assert (R/n).read_bytes()==(B/n).read_bytes();protected[str(R/n)]=sha(R/n)
for n,h in frozen_sources.items():protected[str(R/n)]=h
for p in [current,oldfile,suitefile,initialsuite,baseline,generator,W/'new-routing-test-source.json',W/'build-input-freeze-initial-failed.json',W/'ring-branch-test-correction.json',W/'final-field-provenance.json']:
 protected[str(p)]=sha(p)
pack=read(R/'translations/scheduled-routes-v1.2.36/pack.json');canonical=read(R/'translations/scheduled-routes-v1.2.36/english-sources.json');authorEnglish=read(W/'gnomeregan_scarlet/english-sources.json');candidate=read(W/'root-reviewed/gnomeregan_scarlet/edited.json');meta=read(W/'metadata.json');full=read(W/'installed-records.json');summary=read(W/'summary-metadata.json');currentmeta=read(W/'current-primary-own-id-metadata.json')['records'];boundaries=read(W/'gnomeregan_scarlet/source-boundaries.json');sanity=read(W/'gnomeregan_scarlet/source-sanity.json')['records'];metaref=read(W/'metadata-reference.json')
assert sha(W/'installed-records.json')==metaref['decodedInstalledRecordsSHA256'] and sha(W/'summary-metadata.json')==metaref['summaryMetadataSHA256']
spec=importlib.util.spec_from_file_location('ring_review_fetch',R/'tools/fetch_quest_sources.py');fetch=importlib.util.module_from_spec(spec);spec.loader.exec_module(fetch)
dec=json.JSONDecoder();source_checks={};provenance=read(W/'final-field-provenance.json')['fields']
for q,npc,name,side in [('2947',6826,'Talvash del Kissel',1),('2949',3412,'Nogg',2)]:
 htmlfile=W/'gnomeregan_scarlet'/f'{q}-wowhead.html';raw=htmlfile.read_text(encoding='utf8');english=fetch.parse_wowhead(raw)
 assert english==canonical[q]['english']==authorEnglish[q]['english'];assert pack['drafts'][q]==candidate[q]
 assert sha(htmlfile)==canonical[q]['sourceHTMLSHA256']==boundaries[q]['sourceHTMLSHA256']==currentmeta[q]['sourceHTMLSHA256']
 assert full[q]==meta[q]==sanity[q]['installedRecord'] and full[q]['S']==summary[q]==currentmeta[q]['installedSummary']
 assert meta[q]['3']==[[npc]] and meta[q]['8']==[english['objective']]
 own=[dec.raw_decode(raw[m.end():])[0] for m in re.finditer(r'\$\.extend\(g_quests\['+q+r'\],\s*',raw)];assert own and all(x==own[0] for x in own);assert own[0]['id']==int(q) and own[0]['side']==side and own[0]==currentmeta[q]['ownQuest']
 gathers={}
 for m in re.finditer(r'WH\.Gatherer\.addData\(\s*(\d+)\s*,\s*\d+\s*,\s*',raw):gathers.setdefault(m[1],[]).append(dec.raw_decode(raw[m.end():])[0])
 own_g=[t[q] for t in gathers['5'] if q in t];assert own_g and all(x==own_g[0] for x in own_g) and own_g[0]['_side']==side
 markup=[dec.raw_decode(raw[m.end():])[0] for m in re.finditer(r'WH\.markup\.printHtml\(\s*',raw)]
 ends=[re.search(r'\[icon name=quest-end\]End: \[url=/forever/npc=(\d+)/[^\]]+\]([^\[]+)\[/url\]',s) for s in markup if isinstance(s,str)];ends=[m for m in ends if m];assert len(ends)==1 and int(ends[0][1])==npc and ends[0][2]==name
 assert '1' not in gathers
 fields={}
 for f in ['title','detail','objective','progress','complete']:
  e=english[f];my=pack['drafts'][q][f];proof=next(x for x in provenance if x['id']==int(q) and x['field']==f)
  assert textsha(e)==proof['englishSHA256']==boundaries[q]['fields'][f]['englishSHA256'];assert textsha(my)==proof['finalEditedSHA256']
  fields[f]={'englishSHA256':textsha(e),'myanmarSHA256':textsha(my)}
 source_checks[q]={'sourceHTML':str(htmlfile),'sourceHTMLSHA256':sha(htmlfile),'canonicalAllFiveFieldsEqualFreshParse':True,'fields':fields,'sourceEndMarkup':ends[0][0],'installedTypedNPCList':meta[q]['3'],'installedFullS':meta[q]['S'],'exactCurrentOwnIDSide':own[0]['side'],'exactCurrentQuestGathererSide':own_g[0]['_side'],'observedGathererTypes':sorted(gathers),'typedNPCGathererTable':'Not present in these pages; no claim made. Source quest-end NPC link and typed installed NPC list corroborate the actor.'}
assert canonical['2947']['english']['objective']==canonical['2949']['english']['objective'] and pack['drafts']['2947']['objective']==pack['drafts']['2949']['objective']
assert canonical['2947']['english']['complete']!=canonical['2949']['english']['complete'] and pack['drafts']['2947']['complete']!=pack['drafts']['2949']['complete']
assert 'gnomes' in canonical['2949']['english']['complete'].lower() and 'gnomes' not in canonical['2947']['english']['complete'].lower();assert 'Gnomes' in pack['drafts']['2949']['complete'] and 'Gnomes' not in pack['drafts']['2947']['complete']
assert 'I made that ring' in canonical['2947']['english']['complete'] and 'not mine' in canonical['2949']['english']['complete']
assert all(t in pack['drafts']['2947']['complete'] for t in ['ငါလုပ်ထားတာပဲ','ကိုးထပ်']) and all(t in pack['drafts']['2949']['complete'] for t in ['ငါ့ဟာ မဟုတ်ဘူး','Gnomes','Golem'])
catalog=W/'build-v1.2.36/Myanmar_Forever_NorthshireTest/Catalogs/Northshire.lua';assert sha(catalog)==correction['catalogSHA256']=='ad747d5cfddbcf4305df840aa7a01448816e09d69ddc7f2eba83ef1b717818fb';protected[str(catalog)]=sha(catalog);catalog_text=catalog.read_text(encoding='ascii')
def fresh():
 lua=LuaRuntime(unpack_returned_tuples=True,register_eval=False,register_builtins=False);a=lua.table();lua.execute(catalog_text,'MyanmarForever',a);lua.globals().A=a;assert lua.eval('_VERSION')=='Lua 5.1';return lua,a
lua,a=fresh()
try:lua.execute(old)
except LuaError as ex:old_failure=str(ex);assert 'Ring faction handoffs collapsed' in old_failure
else:raise AssertionError('Old assertion unexpectedly accepted actual built catalog')
lua,a=fresh();lua.execute(new)
built_hashes={str(q):{f:textsha(a.quests[q][f]) for f in ['objective','complete']} for q in [2947,2949]}
mutations=[('collapse completions','A.quests[2949].complete=A.quests[2947].complete'),('swap completions','A.quests[2947].complete,A.quests[2949].complete=A.quests[2949].complete,A.quests[2947].complete'),('alias quest records','A.quests[2949]=A.quests[2947]'),('corrupt one shared objective',"A.quests[2949].objective='UNRELATED_INSTRUCTION'"),('remove source-specific Gnomes label',"A.quests[2949].complete=A.quests[2949].complete:gsub('Gnomes','OTHER')"),('inject Gnomes into wrong branch',"A.quests[2947].complete=A.quests[2947].complete..' Gnomes'"),('mismatch English branch title',"A.quests[2949].en='WRONG TITLE'")]
controls=[]
for name,mutation in mutations:
 lua,a=fresh();lua.execute(mutation)
 try:lua.execute(new)
 except LuaError as ex:assert 'Ring faction handoffs collapsed' in str(ex);controls.append({'case':name,'mutation':mutation,'result':'REJECTED','failure':str(ex)})
 else:raise AssertionError('Malformed control accepted:'+name)
lua,a=fresh();lua.execute(new)
buildlog=(W/'build.log').read_text(encoding='utf8');assert '3135: Ring faction handoffs collapsed' in buildlog and '"unicodeRoundTrip": "passed for every field"' in buildlog
for p,h in protected.items():assert sha(Path(p))==h,('Protected input changed during independent review',p)
report={'result':'PASS','targetVersion':'1.2.36','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Fresh independent review of one new Lua assertion correction only; no translation, product, author, candidate, shared checkpoint or Git mutation.','commands':{'independentCheck':[str(P/'work/venv/Scripts/python.exe'),'-B','-X','utf8',str(Path(__file__))],'historicalRuntimeFileInventory':['git','ls-files','-z','--','Myanmar_Forever_NorthshireTest'],'testedPythonOriginalCommand':pyreceipt['command']},'sourceReview':{'result':'PASS','quests':source_checks,'finding':'Both canonical English and reviewed Myanmar objectives legitimately offer the same keep-ring-or-find-engraver choice. Alliance2947 completion says its speaker made the ring and describes his former shop; Horde2949 says it is not his and speculates that gnomes stole golem plans. Distinct source quest-end actors and side flags corroborate those stories. Gnomes is a source-supported retained identity label specific to2949 completion. No product source or translation correction is indicated.','englishObjectiveSHA256':textsha(canonical['2947']['english']['objective']),'myanmarObjectiveSHA256':textsha(pack['drafts']['2947']['objective'])},'codeReview':{'result':'PASS','oldAssertion':old,'newAssertion':new,'beforeSHA256':sha(oldfile),'afterSHA256':sha(current),'unifiedDiff':''.join(difflib.unified_diff(oldtext.splitlines(True),newtext.splitlines(True),fromfile='initial-failed/tools/release_tests.lua',tofile='current/tools/release_tests.lua')),'exactlyOneAssertionLineChanged':True,'historical87GroupsFullSourcePrefixUnchanged':True,'historicalNormalizedSHA256':textsha(base),'newSuiteSHA256':sha(suitefile),'generatorReadOnlySuiteRegeneration':'PASS; AST executed only read-only prefix before first file-write assignment; generated suite exactly equals current suite','routingSourceReceiptHashesMatch':True},'execution':{'engine':'lupa.lua51 / Lua 5.1','catalog':str(catalog),'catalogSHA256':sha(catalog),'originalFailureReproduced':old_failure,'correctedAssertionOnActualFailedBuildCatalog':'PASS','freshEnvironmentForEveryCase':True,'negativeControls':controls,'postControlsFreshBaseline':'PASS','actualEncodedFieldSHA256':built_hashes,'initialFailedBuildPreserved':True,'initialBuildFontRoundtripEvidence':'Retained initial log records successful unicode/glyph/shaping checks, then expected Ring assertion failure; no full package success claimed.'},'freezeVerification':{'result':'PASS','initialNonTestBuildInputs':frozen_sources,'frozenAuthorFiles':len(author_hashes),'frozenAuthorHashes':author_hashes,'frozenAuthorManifestPins':{g:v['manifestSHA256'] for g,v in authors['partitions'].items()},'finalCandidateFiles':len(candidate_hashes),'finalCandidateHashes':candidate_hashes,'candidateHistoryCopiesMatch':True,'testedPythonSourceFiles':pyreceipt['sourceFiles'],'testedPythonSourceHashCount':len(pyreceipt['sourceFiles']),'priorPythonTestResult':'42 tests OK; all tested sources unchanged; unnecessary rerun avoided','runtimeBASEFilesBytePreserved':len(basefiles),'allProtectedInputsRehashedUnchangedAtEnd':len(protected)},'judgment':'Corrects a false assumption in the new test and strengthens branch separation using the source-supported shared objective and distinct recipient completion identity. It rejects collapse, swap, aliasing, objective divergence and source-label damage. Exact text provenance, field completeness, general title routing, and broader package checks remain separate existing checks; this guard alone is not a claim that arbitrary equal corruption of both objectives could be detected.','requiredChanges':[],'adjacentFindingReportedToReleaseOwner':{'file':str(W/'run_build.py'),'finding':'At review start, build command selected build-v1.2.36-r2 while post-build validation read still selected build-v1.2.36/validation.json. Reported separately for owner correction before r2; outside this assertion-only review.'},'remainingRequiredWork':['Fresh full89Lua/font/catalog/ZIP r2 build by release owner; this isolated review does not replace package validation.'],'pending':{'nativeMyanmarProofreading':'pending; not claimed','currentLiveForeverVerification':'not tested; not claimed','newPronunciationNativeReview':'pending','controllerHardwareVerification':'not tested'}}
wrapper=W/'run_build.py';wrapper_text=wrapper.read_text(encoding='utf8');wrapper_receipt=read(W/'test-wrapper-path-correction.json')
assert sha(wrapper)==wrapper_receipt['afterSHA256']=='780039dca44611ede197d40c447d1cdf1fcd1af944d831deea8340175d5664c6'
assert "str(W/'build-v1.2.36-r2')" in wrapper_text and "read(W/'build-v1.2.36-r2/validation.json')" in wrapper_text and "W/'build-v1.2.36/validation.json'" not in wrapper_text
compile(wrapper_text,str(wrapper),'exec')
delivery=W/'release_delivery.py';assert "BUILD=W/f'build-v{V}-r2'" in delivery.read_text(encoding='utf8')
report['adjacentFindingReportedToReleaseOwner'].update(result='RESOLVED; independently verified before fresh r2 build',correctedWrapperSHA256=sha(wrapper),correctionReceiptSHA256=sha(W/'test-wrapper-path-correction.json'),bothBuildOutputAndValidationReadPointAtR2=True,compile='PASS',deliveryBuildPointsAtR2=True,deliveryHelperSHA256=sha(delivery),interimWrapperRun='Release owner confirms no interim r2 wrapper failure was run; review does not claim independent process-history verification.')
assert OUT.resolve().parent==(W/'independent-review').resolve() and OUT.name=='ring-branch-test-review.json'
OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps({'result':report['result'],'report':str(OUT),'reportSHA256':sha(OUT),'authors':len(author_hashes),'candidates':len(candidate_hashes),'runtimeBASEFiles':len(basefiles),'pythonSourceHashes':len(pyreceipt['sourceFiles']),'oldAssertion':'FAIL reproduced','newAssertion':'PASS','negativeControlsRejected':len(controls),'protectedInputsUnchanged':len(protected)},ensure_ascii=False))
