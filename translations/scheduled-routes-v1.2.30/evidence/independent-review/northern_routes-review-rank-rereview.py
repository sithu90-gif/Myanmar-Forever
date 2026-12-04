import ast,copy,datetime,hashlib,json,re,sys
from pathlib import Path
D=Path(__file__).resolve().parent;W=D.parent;A=W/'northern_routes';C=W/'root-reviewed/northern_routes';H=W/'candidate-history/round1/northern_routes';R=W.parent/'Myanmar-Forever-v1.2.30'
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
tsha=lambda t:hashlib.sha256(t.encode('utf8')).hexdigest() if t is not None else None
write=lambda p,v:p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
NAMES=['edited.json','pronunciations.json','review-audit.json','annotation-exceptions.json','accepted-corrections.json'];assert sorted(p.name for p in C.iterdir())==sorted(NAMES)
final=D/'northern_routes-correction-review.json';oldSHA='4c04ce8197975db35b374ad249cd42973c0f1ae43397345d8a339f96ce034a6e';assert sha(final)==sha(H/'correction-review.json')==oldSHA
prior=read(H/'correction-review.json');archiveHashes={n:sha(H/n) for n in NAMES};assert archiveHashes==prior['candidateHashesAfter']
assert all((H/n).read_bytes()==(A/n).read_bytes() for n in NAMES[:-1])
initial=D/'northern_routes.json';initialSHA=sha(initial);assert initialSHA=='9472093dc776ebbc6480c78d6a6998b9db7f85ebc91ed432d5682459ce632d0c'
proposalPath=D/'northern_routes-rank-core-fixes.json';proposalSHA=sha(proposalPath);assert proposalSHA=='ab6b424d3baebfdd5397f0a0b54d61d64f69b62e9fc3a37f0ab933f35d624f76';proposal=read(proposalPath)
normalizedPath=D/'northern_routes-rank-core-root-approved.json';normalizedSHA=sha(normalizedPath);normalized=read(normalizedPath);assert normalized['originalReportSHA256']==proposalSHA
expectedIssues=[dict(i,id=q['id']) for q in proposal['quests'] for i in q['issues']];assert normalized['issues']==expectedIssues and normalized['pronunciationOverrides']==proposal['pronunciationOverrides'] and normalized['semanticContractChanges']==[]
freeze=read(A/'frozen-artifact-hashes.json');assert len(freeze['sha256'])==70 and all(sha(A/n)==h for n,h in freeze['sha256'].items())
before={n:sha(C/n) for n in NAMES};ed=read(C/'edited.json');old=read(H/'edited.json');en=read(A/'english-sources.json');pron=read(C/'pronunciations.json');oldpron=read(H/'pronunciations.json');reviews={str(x['id']):x for x in read(C/'review-audit.json')};oldreviews={str(x['id']):x for x in read(H/'review-audit.json')};prov=read(A/'comparison-provenance.json');accepted=read(C/'accepted-corrections.json')
changed=[(q,f) for q in old for f in old[q] if old[q][f]!=ed[q][f]];assert set(changed)=={('523',f) for f in ['title','detail','objective','progress']} and len(changed)==4
for i in expectedIssues:
 q,f=str(i['id']),i['field'];assert old[q][f]==i['old'] and ed[q][f]==i['new']==i['proposedFullField'];assert tsha(en[q]['english'][f])==i['englishSHA256'];assert tsha(old[q][f])==i['reviewedMyanmarSHA256'] and tsha(ed[q][f])==i['proposedMyanmarSHA256']
assert len(accepted['changes'])==4 and accepted['originalAuthorImmutable']
for x in accepted['changes']:
 i=next(i for i in expectedIssues if i['id']==x['id'] and i['field']==x['field']);assert x['englishSHA256']==i['englishSHA256'] and x['priorMyanmarSHA256']==i['reviewedMyanmarSHA256'] and x['correctedMyanmarSHA256']==i['proposedMyanmarSHA256']
assert {k for k in pron if pron[k]!=oldpron[k]}==set(proposal['pronunciationOverrides']);assert set(pron)==set(oldpron)
for k,v in proposal['pronunciationOverrides'].items():assert pron[k]==v
assert (C/'annotation-exceptions.json').read_bytes()==(H/'annotation-exceptions.json').read_bytes()
sys.path.insert(0,str(R/'tools'));import build_release as b
from fetch_quest_sources import parse_wowhead
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'));from linguistic_lint import lint
assert not lint(ed,pron,read(C/'annotation-exceptions.json'))
fieldrows=[];aliascount=0
for q,fs in ed.items():
 assert parse_wowhead((A/(q+'-wowhead.html')).read_text(encoding='utf8'))==en[q]['english'];assert sha(A/(q+'-wowhead.html'))==en[q]['sourceHTMLSHA256'];b.validate_fields(q,fs,en[q],reviews[q],set())
 for f,t in fs.items():
  e=en[q]['english'][f];ev=reviews[q]['fields'][f];assert ev['englishSHA256']==prov['fields'][q][f]['englishSHA256']==tsha(e)
  for k,v in ev.items():
   if k.casefold() in {'myanmarsha256','editedsha256','finaleditedsha256','readmyanmarsha256','readfinaleditedsha256'}:assert v==tsha(t),(q,f,k);aliascount+=1
  assert prov['fields'][q][f]['editedSHA256']==tsha(old[q][f]);assert ev['rawDeepLSHA256']==oldreviews[q]['fields'][f]['rawDeepLSHA256']==prov['fields'][q][f]['rawDeepLSHA256']
  if (q,f) in changed:
   assert ev['authorEditedSHA256']==ev['authorFinalEditedSHA256']==tsha(old[q][f])
  else:assert ev==oldreviews[q]['fields'][f]
  assert re.findall(r'<[^>]+>',e)==re.findall(r'<[^>]+>',t) and re.findall(r'\d+',e)==re.findall(r'\d+',t)
  assert len(re.findall(r'\n\s*\n',e))==len(re.findall(r'\n\s*\n',t))
  fieldrows.append({'id':int(q),'field':f,'englishSHA256':tsha(e),'round1MyanmarSHA256':tsha(old[q][f]),'candidateMyanmarSHA256':tsha(t),'changedThisRound':(q,f) in changed,'review':'Fresh focused whole-field English/Myanmar reread PASS' if (q,f) in changed else 'Conserved byte-identical to prior75-field independent reread under archived4c04 review'})
assert aliascount==225
assert 'Baron Vardus' in en['523']['english']['detail'] and 'Head of Baron Vardus' in en['523']['english']['objective'];assert 'Baron Vardus (ဘဲရန် ဗားဒပ်စ်)' in ed['523']['detail'] and 'Head of Baron Vardus (ဟက်ဒ် အော့ဗ် ဘဲရန် ဗားဒပ်စ်)' in ed['523']['objective']
seed=read(W/'maintained-pronunciations.json');assert not any(k.casefold()=='baron' for k in seed);assert seed['Baron Revilgaz']=='ဘဲရန် ရဲဗီလ်ဂက်ဇ်' and seed['Baron Marinous']=='ဘဲရန် မရီနပ်စ်'
sc=read(A/'semantic-contracts.json');ic=read(A/'identity-contracts.json');sp=A/'check_semantics.py';tree=ast.parse(sp.read_text(encoding='utf8'));fn=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='check');scope={'re':re,'ic':ic,'sc':sc,'en':en,'sha':tsha};exec(compile(ast.Module(body=[fn],type_ignores=[]),str(sp),'exec'),scope);check=scope['check'];assert not check(ed)
controls=[]
def bad(name,q,f,change,expected):
 fixture=copy.deepcopy(ed);oldtext=fixture[q][f];fixture[q][f]=change(oldtext);assert fixture[q][f]!=oldtext
 issues=check(fixture);assert any(x[2]==expected for x in issues),(name,issues)
 controls.append({'name':name,'id':int(q),'field':f,'expectedFailure':expected,'detected':issues,'result':'REJECTED_AS_EXPECTED'})
bad('wrong-mote-count','642','objective',lambda t:t.replace(' 12 ခု',' 21 ခု'),'numeric-target')
def target(t):
 out=t.replace('Recovered Tomes (ရီကာဗာဒ် တိုးမ်ဇ်) 5 အုပ်','Recovered Tomes (ရီကာဗာဒ် တိုးမ်ဇ်) အုပ်').replace('Worn Leather Book (ဝေါန် လက်သာ ဘွတ်ခ်)','Worn Leather Book (ဝေါန် လက်သာ ဘွတ်ခ်) 5');assert sorted(re.findall(r'\d+',out))==sorted(re.findall(r'\d+',t));return out
bad('same-digit-wrong-target-five-on-leather-book','540','objective',target,'numeric-target')
bad('same-count-wrong-target-warmongers','504','objective',lambda t:t.replace('Crushridge Warmongers','Crushridge ogres'),'numeric-target')
bad('north-to-south','537','detail',lambda t:t.replace('မြောက်ဘက်','တောင်ဘက်'),'direction')
bad('east-to-west','642','detail',lambda t:t.replace('အရှေ့ဘက်','အနောက်ဘက်'),'direction')
bad('stout-condition-inverted','535','detail',lambda t:t.replace('ယူလာပေးရင်','ယူမလာပေးရင်'),'actions')
bad('rumor-made-certain','684','complete',lambda t:t.replace('ကောလာဟလ ရှိတယ်','သေချာတယ်'),'actions')
bad('princess-incorrectly-freed','642','complete',lambda t:t.replace('လွတ်မြောက်ဖို့တော့ အဝေးကြီး လိုသေးတယ်','လွတ်မြောက်သွားပြီ'),'actions')
bad('conflicting-count-injection','682','objective',lambda t:t.replace('Stromgarde Badges','Stromgarde Badges 7'),'actions')
def reverse(t):a,b=t.split('\n\n');return b+'\n\n'+a
bad('reversed-mage-head-stages','537','objective',reverse,'order')
bad('wrong-loremaster-identity','540','objective',lambda t:t.replace('Loremaster Dibbs','Loremaster Dibb'),'identity')
bad('dozens-dropped','685','detail',lambda t:t.replace('ဒါဇင်ပေါင်းများစွာ','အနည်းငယ်'),'written')
bad('readable-clue-layout-collapsed','551','detail',lambda t:t.replace('\n\n\n      Nagaz',' Nagaz'),'written')
fixture=copy.deepcopy(ed);fixture['684']['progress']=fixture['684']['progress'].replace('<class>','');audit=copy.deepcopy(reviews['684']);audit['fields']['progress']['myanmarSHA256']=tsha(fixture['684']['progress'])
try:b.validate_fields('684',fixture['684'],en['684'],audit,set())
except AssertionError as exc:assert 'Changed placeholder' in str(exc);controls.append({'name':'class-marker-dropped','result':'REJECTED_AS_EXPECTED','error':str(exc)})
else:raise AssertionError('Marker loss fixture passed')
for f in ['title','detail','objective','progress']:
 fixture=copy.deepcopy(ed);fixture['523'][f]=old['523'][f];fail=lint(fixture,pron,read(C/'annotation-exceptions.json'));assert fail,(f,'Old core passed real lint')
 controls.append({'name':'old-Baron-core-restored-'+f,'id':523,'field':f,'actualLinguisticLintIssues':fail,'result':'REJECTED_AS_EXPECTED'})
for term in proposal['pronunciationOverrides']:
 fixture=copy.deepcopy(pron);fixture[term]=oldpron[term];fail=lint(ed,fixture,read(C/'annotation-exceptions.json'));assert fail,(term,'Old dictionary core passed actual lint')
 controls.append({'name':'old-Baron-dictionary-restored-'+term,'actualLinguisticLintIssues':fail,'result':'REJECTED_AS_EXPECTED'})
assert len(controls)==21
screen=W/'maintained-identity-screen.json';screenSHA=sha(screen);initialReport=read(initial);assert screenSHA==initialReport['rootScreenSHA256']=='3e5c5628e015149e3b2f9cbd29b583ebc5107604a7ebdc8803a17afda1446ff8'
for row,disp in zip(read(screen)['partitions']['northern_routes'],initialReport['maintainedIdentityScreenDispositions']):
 assert {k:disp[k] for k in ['id','field','missingMaintainedEnglishMatches']}==row
 q,f=str(row['id']),row['field'];assert disp['englishSHA256']==tsha(en[q]['english'][f]) and disp['reviewedMyanmarSHA256']==tsha(ed[q][f]);assert [x['term'] for x in disp['termDispositions']]==row['missingMaintainedEnglishMatches']
# Genuine immutable-author provenance recheck: preserve all root validation logic, redirect only final WRITE.
vp=W/'verify_workers.py';src=vp.read_text(encoding='utf8');needle="(W/filename if len(groups)==3 else W/groups[0]/filename).write_text";assert src.count(needle)==1
raw=D/'northern_routes-review-rank-raw.json';patched=src.replace(needle,"Path("+repr(str(raw))+").write_text");saved=sys.argv[:];sys.argv=[str(vp),'northern_routes'];exec(compile(patched,str(vp),'exec'),{'__name__':'__main__','__file__':str(vp)});sys.argv=saved
stamp=datetime.datetime.now(datetime.timezone.utc).isoformat();controlFile=D/'northern_routes-review-rank-controls.json';write(controlFile,{'result':'PASS','positiveIdentityContracts':15,'positiveSemanticContracts':31,'meaningfulBadControls':controls,'candidateEditedSHA256':sha(C/'edited.json'),'candidatePronunciationsSHA256':sha(C/'pronunciations.json'),'checkedAtUTC':stamp})
after={n:sha(C/n) for n in NAMES};assert after==before;assert sha(final)==sha(H/'correction-review.json')==oldSHA and sha(initial)==initialSHA and sha(proposalPath)==proposalSHA and sha(normalizedPath)==normalizedSHA and sha(screen)==screenSHA;assert archiveHashes=={n:sha(H/n) for n in NAMES};assert all(sha(A/n)==h for n,h in freeze['sha256'].items())
sourceHashes={n:sha(A/n) for n in ['english-sources.json','source-boundaries.json','source-sanity.json','comparison-provenance.json','semantic-contracts.json','identity-contracts.json','frozen-artifact-hashes.json']};sourceHashes.update({q+'-wowhead.html':sha(A/(q+'-wowhead.html')) for q in ed})
report={'result':'PASS','partition':'northern_routes','questIDs':15,'fieldSlots':75,'sourcedFields':75,'enabledFields':75,'resolvedInitialFindings':0,'resolvedCrossAuthorRankCoreFindings':4,'remainingRequiredFindings':[],'issues':[],'candidateHashesBefore':before,'candidateHashesAfter':after,'candidateFileNamesExactly':NAMES,'candidateFieldChangesThisRound':4,'candidateDictionaryChangesThisRound':3,'candidateConservation':'PASS71/75 slots byte-identical to archived independently reread round1; only4 proposed523 annotations and3 dictionary overrides applied. Exceptions unchanged.','sourceAndMyanmarReview':{'result':'PASS','freshFocusedWholeFieldsReread':4,'fields':['523.title','523.detail','523.objective','523.progress'],'sourceIdentity':'Actual primary English Baron Vardus and Head of Baron Vardus retained; no inferred Classic substitution.','meaning':'Only pronunciation core changed; narrator, rank/name identity, alternative north-valley location uncertainty, justice demand and no-impunity command conserved.','priorFull75FieldRereadArchive':'candidate-history/round1/northern_routes/correction-review.json','priorFullReviewSHA256':oldSHA,'unaffectedSlotsConserved':71,'fieldChecks':fieldrows},'appliedProposal':{'file':proposalPath.name,'SHA256':proposalSHA,'originalUnchanged':True,'rootApprovedNormalizationFile':normalizedPath.name,'rootApprovedNormalizationSHA256':normalizedSHA,'normalizationVerified':'Exactly flattened quests[].issues plus id; source/author/proposed text hashes and3 dictionary overrides unchanged.','semanticContractChanges':[],'semanticNeedleRepairNeeded':False},'archiveRound1':{'reviewFile':'candidate-history/round1/northern_routes/correction-review.json','reviewSHA256':oldSHA,'all5CandidateFileHashes':archiveHashes,'allByteExactAndUnchanged':True},'frozenAuthorHashesBefore':freeze['sha256'],'frozenAuthorHashesAfter':freeze['sha256'],'frozenManifestSHA256':sha(A/'frozen-artifact-hashes.json'),'frozenAuthorIntegrity':'PASS70/70 before and after','sourceHashesBefore':sourceHashes,'sourceHashesAfter':sourceHashes,'checks':{'actualLinguisticLint':'PASS75 fields using current candidate dictionary/exceptions','actualBuildReleaseValidateFields':'PASS15quests/75fields','canonicalAliasValuesChecked':aliascount,'historicalAuthorHashAliases':'PASS4 changed fields explicitly named authorEditedSHA256/authorFinalEditedSHA256','sourceAndRawProvenance':'PASS75 English/raw hashes; frozen raw input/output/index evidence remains original;4 original edited hashes are historical and new candidate hashes are guarded in proposals/audit/accepted-corrections','primaryReparse':'PASS75','markersDigitsParagraphs':'PASS75','identityContracts':15,'semanticContracts':31,'semanticNeedleChanges':0,'meaningfulBadControls':21,'controlsBreakdown':'14 source-semantic controls plus4 old-core field restorations and3 old-core dictionary restorations; actual lint rejects all7rank controls','semanticReceipt':controlFile.name,'semanticReceiptSHA256':sha(controlFile),'actualScopedRootVerifier':'PASS on immutable author evidence; ONLY final WRITE redirected; current candidate lint/validate/contracts run separately above','rootVerifierFileSHA256':sha(vp),'rootVerifierReceipt':raw.name,'rootVerifierReceiptSHA256':sha(raw)},'rankConsistency':{'newCore':'ဘဲရန်','dictionaryOverrides':proposal['pronunciationOverrides'],'maintainedCompoundReferences':{'Baron Revilgaz':seed['Baron Revilgaz'],'Baron Marinous':seed['Baron Marinous']},'maintainedTermFileSHA256':sha(W/'maintained-pronunciations.json'),'standaloneSeedBaronPresent':False,'historicalSeedVariantsUnchanged':{k:seed[k] for k in ['Baron Longshore','Baron Aquanis','Head of the Baron']},'scope':'Consistent assisted rank core for NEW annotations; historical spellings untouched, native approval pending. Root owns comprehensive cross-partition active-casefold gate.'},'rootScreenSHA256':screenSHA,'maintainedIdentityScreenBinding':{'result':'PASS','rootScreenSHA256':screenSHA,'exactRootPartitionRowsSHA256':initialReport['broadMaintainedIdentityScreen']['rootFinalScreenBinding']['exactRootPartitionRowsSHA256'],'rows':17,'terms':22,'allEnglishAndCandidateMyanmarHashesMatch':True,'dispositionsConserved':True,'remainingUnresolved':0},'initialReviewSHA256':initialSHA,'sourceCaveatsConserved':prior['sourceCaveatsConserved'],'upstreamPins':initialReport['upstreamPins'],'metadataPins':initialReport['metadataPins'],'nativeMyanmarProofreading':'pending','newPronunciationApproval':'pending; cross-author consistency is not native or user phonetic certification','currentLiveVerification':'not tested','controllerHardwareVerification':'not tested','scopeLimit':'Approval of these exact5 current northern candidate files only. Later changed annotations/dictionary require affected repeat review.','writes':'Only canonical northern_routes-correction-review.json under prior4c04 SHA guard and uniquely northern_routes-review-prefixed script/receipts. Author70, candidate5, archives, original proposal, initial PASS and shared/product/Git/state files unchanged.','checkedAtUTC':stamp}
assert sha(final)==oldSHA
write(final,report)
assert read(final)['candidateHashesAfter']=={n:sha(C/n) for n in NAMES};assert sha(H/'correction-review.json')==oldSHA and sha(initial)==initialSHA and sha(proposalPath)==proposalSHA and sha(normalizedPath)==normalizedSHA and all(sha(A/n)==h for n,h in freeze['sha256'].items())
print(json.dumps({'result':'PASS','resolvedRankFields':4,'dictionaryOverrides':3,'conservedOtherSlots':71,'canonicalAliases':aliascount,'meaningfulBadControls':21,'candidateHashesAfter':after,'correctionReviewSHA256':sha(final),'all70AuthorFilesAndArchivesUnchanged':True},ensure_ascii=False))
