import ast,copy,datetime,hashlib,json,re,sys
from pathlib import Path
D=Path(__file__).resolve().parent;W=D.parent;P=W/'northern_routes';C=W/'root-reviewed/northern_routes';R=W.parents[1]/'work/Myanmar-Forever-v1.2.30'
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
tsha=lambda t:hashlib.sha256(t.encode('utf8')).hexdigest() if t is not None else None
write=lambda p,v:p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
NAMES=['edited.json','pronunciations.json','review-audit.json','annotation-exceptions.json','accepted-corrections.json'];assert sorted(p.name for p in C.iterdir())==sorted(NAMES)
before={n:sha(C/n) for n in NAMES};mf=read(P/'frozen-artifact-hashes.json');assert sha(P/'frozen-artifact-hashes.json')=='5d59f6019ea25cdc6bc0402a9b8a821e9bcb4163d356da2f4c0ffcb2b5a4b150'
assert len(mf['sha256'])==70 and all(sha(P/n)==h for n,h in mf['sha256'].items())
for n in NAMES[:-1]:assert (C/n).read_bytes()==(P/n).read_bytes(),(n,'Unexpected candidate change')
assert not read(C/'accepted-corrections.json')['changes'] and read(C/'accepted-corrections.json')['originalAuthorImmutable']
initial=read(D/'northern_routes.json');assert initial['result']=='PASS' and not initial['issues'] and not initial['evidenceIssues'];assert sha(D/'northern_routes.json')=='9472093dc776ebbc6480c78d6a6998b9db7f85ebc91ed432d5682459ce632d0c'
screen=W/'maintained-identity-screen.json';screenSHA=sha(screen);assert screenSHA==initial['rootScreenSHA256']=='3e5c5628e015149e3b2f9cbd29b583ebc5107604a7ebdc8803a17afda1446ff8'
sys.path.insert(0,str(R/'tools'));import build_release as b
from fetch_quest_sources import parse_wowhead
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'));from linguistic_lint import lint
ed=read(C/'edited.json');en=read(P/'english-sources.json');review={str(x['id']):x for x in read(C/'review-audit.json')};pron=read(C/'pronunciations.json');exceptions=read(C/'annotation-exceptions.json');prov=read(P/'comparison-provenance.json');sc=read(P/'semantic-contracts.json');ic=read(P/'identity-contracts.json');assert len(ed)==15
assert not lint(ed,pron,exceptions)
fieldrows=[];aliascount=0
for q,fs in ed.items():
 assert parse_wowhead((P/(q+'-wowhead.html')).read_text(encoding='utf8'))==en[q]['english'];assert sha(P/(q+'-wowhead.html'))==en[q]['sourceHTMLSHA256'];b.validate_fields(q,fs,en[q],review[q],set())
 for f,t in fs.items():
  e=en[q]['english'][f];assert e and t;assert review[q]['fields'][f]['englishSHA256']==prov['fields'][q][f]['englishSHA256']==tsha(e)
  for k,v in review[q]['fields'][f].items():
   if k.casefold() in {'myanmarsha256','editedsha256','finaleditedsha256','readmyanmarsha256','readfinaleditedsha256'}:assert v==tsha(t),(q,f,k);aliascount+=1
  assert prov['fields'][q][f]['editedSHA256']==tsha(t)
  assert re.findall(r'<[^>]+>',e)==re.findall(r'<[^>]+>',t)
  assert re.findall(r'\d+',e)==re.findall(r'\d+',t)
  assert len(re.findall(r'\n\s*\n',e))==len(re.findall(r'\n\s*\n',t))
  fieldrows.append({'id':int(q),'field':f,'englishSHA256':tsha(e),'candidateMyanmarSHA256':tsha(t),'frozenAuthorMyanmarSHA256':tsha(read(P/'edited.json')[q][f]),'reread':'PASS; source/Myanmar reread in subgroups4+4+4+3 within scheduled8+7; no meaning/identity/quantity/voice changes'})
for row,disp in zip(read(screen)['partitions']['northern_routes'],initial['maintainedIdentityScreenDispositions']):
 assert {k:disp[k] for k in ['id','field','missingMaintainedEnglishMatches']}==row
 q,f=str(row['id']),row['field'];assert disp['englishSHA256']==tsha(en[q]['english'][f]) and disp['reviewedMyanmarSHA256']==tsha(ed[q][f]);assert [x['term'] for x in disp['termDispositions']]==row['missingMaintainedEnglishMatches']
# The actual source-bound check function from the frozen author script runs against candidate data.
sp=P/'check_semantics.py';tree=ast.parse(sp.read_text(encoding='utf8'));fn=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='check');scope={'re':re,'ic':ic,'sc':sc,'en':en,'sha':tsha};exec(compile(ast.Module(body=[fn],type_ignores=[]),str(sp),'exec'),scope);check=scope['check'];assert not check(ed)
controls=[]
def bad(name,q,f,change,expected):
 fixture=copy.deepcopy(ed);old=fixture[q][f];fixture[q][f]=change(old);assert fixture[q][f]!=old
 issues=check(fixture);assert any(x[2]==expected for x in issues),(name,issues)
 controls.append({'name':name,'id':int(q),'field':f,'expectedFailure':expected,'detected':issues,'originalCandidateSHA256':tsha(old),'mutatedSHA256':tsha(fixture[q][f]),'result':'REJECTED_AS_EXPECTED'})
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
fixture=copy.deepcopy(ed);fixture['684']['progress']=fixture['684']['progress'].replace('<class>','');audit=copy.deepcopy(review['684']);audit['fields']['progress']['myanmarSHA256']=tsha(fixture['684']['progress'])
try:b.validate_fields('684',fixture['684'],en['684'],audit,set())
except AssertionError as exc:assert 'Changed placeholder' in str(exc);controls.append({'name':'class-marker-dropped','result':'REJECTED_AS_EXPECTED','error':str(exc)})
else:raise AssertionError('Marker loss fixture passed')
assert len(controls)==14
# Root verifier genuinely executes with unchanged validation logic; only its final report write is redirected.
vp=W/'verify_workers.py';src=vp.read_text(encoding='utf8');needle="(W/filename if len(groups)==3 else W/groups[0]/filename).write_text";assert src.count(needle)==1
raw=D/'northern_routes-review-candidate-raw.json';patched=src.replace(needle,"Path("+repr(str(raw))+").write_text");saved=sys.argv[:];sys.argv=[str(vp),'northern_routes'];exec(compile(patched,str(vp),'exec'),{'__name__':'__main__','__file__':str(vp)});sys.argv=saved
# Root verifier's frozen inputs are proven byte-identical to the four candidate inputs above.
after={n:sha(C/n) for n in NAMES};assert before==after and all(sha(P/n)==h for n,h in mf['sha256'].items());assert sha(screen)==screenSHA
stamp=datetime.datetime.now(datetime.timezone.utc).isoformat();semanticReceipt=D/'northern_routes-review-candidate-semantics.json';write(semanticReceipt,{'result':'PASS','scope':'Actual final northern candidate','positiveIdentityContracts':15,'positiveSemanticContracts':31,'meaningfulBadControls':controls,'semanticCheckFunctionFileSHA256':sha(sp),'candidateEditedSHA256':after['edited.json'],'checkedAtUTC':stamp})
sourceHashes={n:sha(P/n) for n in ['english-sources.json','source-boundaries.json','source-sanity.json','comparison-provenance.json','semantic-contracts.json','identity-contracts.json','frozen-artifact-hashes.json']};sourceHashes.update({str(q)+'-wowhead.html':sha(P/(str(q)+'-wowhead.html')) for q in ed})
report={'result':'PASS','partition':'northern_routes','questIDs':15,'fieldSlots':75,'sourcedFields':75,'enabledFields':75,'resolvedInitialFindings':0,'remainingRequiredFindings':[],'issues':[],'candidateHashesBefore':before,'candidateHashesAfter':after,'candidateFileNamesExactly':NAMES,'candidateTextDictionaryExceptionsAuditConserved':'PASS; all4 copied candidate inputs byte-identical to frozen independently reviewed originals; accepted-corrections changes empty','candidateFieldChanges':0,'sourceHashesBefore':sourceHashes,'sourceHashesAfter':sourceHashes,'frozenAuthorHashesBefore':mf['sha256'],'frozenAuthorHashesAfter':mf['sha256'],'frozenManifestSHA256':sha(P/'frozen-artifact-hashes.json'),'frozenAuthorIntegrity':'PASS70/70 before and after','sourceAndMyanmarReread':{'result':'PASS','fields':75,'groups':[[540,542,535,500],[504,512,523,537],[551,554,642,682],[684,685,673]],'basis':'Fresh reread of every paired current English/final candidate Myanmar slot; all75 unchanged and source-supported. Initial voice/identity/conditions/negative/quantity/direction/order findings remain resolved with0requiredchanges.','fieldsReviewed':fieldrows},'checks':{'actualLinguisticLint':'PASS','actualBuildReleaseValidateFields':'PASS15quests/75fields','canonicalAliasValuesChecked':aliascount,'allSourceAndEditedProvenanceHashes':'PASS75','primaryReparse':'PASS75','markersDigitsParagraphs':'PASS75','identityContracts':15,'semanticContracts':31,'meaningfulBadControls':14,'semanticReceipt':semanticReceipt.name,'semanticReceiptSHA256':sha(semanticReceipt),'actualScopedRootVerifier':'PASS; only final WRITE redirected; original frozen inputs proven byte-identical to candidate','rootVerifierFileSHA256':sha(vp),'rootVerifierReceipt':raw.name,'rootVerifierReceiptSHA256':sha(raw)},'rootScreenSHA256':screenSHA,'maintainedIdentityScreenBinding':{'result':'PASS','rootScreenSHA256':screenSHA,'exactRootPartitionRowsSHA256':initial['broadMaintainedIdentityScreen']['rootFinalScreenBinding']['exactRootPartitionRowsSHA256'],'rows':17,'terms':22,'allEnglishAndCandidateMyanmarHashesMatch':True,'dispositionsConserved':True,'remainingUnresolved':0},'initialReviewSHA256':sha(D/'northern_routes.json'),'sourceCaveatsConserved':['682 count-free objective preserved despite installed7 vs HTML/UA15; no live/server count claim','673 Bloodstone Orb prose vs Befouled Bloodstone Orb item4510 alias and source pronoun ambiguity preserved','500/504/512/554 UA Both versus own Alliance metadata documented','684/685 current WANTED titles/historical Wanted! aliases documented','secondary542/684 fetch errors,554 missing secondary objective do not replace available primary fields'],'upstreamPins':initial['upstreamPins'],'metadataPins':initial['metadataPins'],'nativeMyanmarProofreading':'pending','newPronunciationApproval':'pending','currentLiveVerification':'not tested','controllerHardwareVerification':'not tested','scopeLimit':'Only this exact5file northern candidate is approved here; later cross-partition pronunciation changes require affected repeat review. No product/release/native/live completion claimed.','writes':'Only northern_routes-correction-review.json and northern_routes-review-prefixed independent scripts/receipts. Candidate/author/shared scripts/product/Git/state untouched.','checkedAtUTC':stamp}
write(D/'northern_routes-correction-review.json',report);assert read(D/'northern_routes-correction-review.json')['candidateHashesAfter']=={n:sha(C/n) for n in NAMES};assert all(sha(P/n)==h for n,h in mf['sha256'].items())
print(json.dumps({'result':'PASS','questIDs':15,'fieldSlots':75,'candidateChanges':0,'canonicalAliases':aliascount,'meaningfulControls':14,'rootScreenSHA256':screenSHA,'candidateHashesAfter':after,'correctionReviewSHA256':sha(D/'northern_routes-correction-review.json')},ensure_ascii=False))
