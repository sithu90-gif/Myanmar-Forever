import json,re,sys,hashlib,datetime,copy,importlib.util
from pathlib import Path
D=Path(__file__).resolve().parent;W=D.parent;P=W/'warlock_routes';C=W/'root-reviewed/warlock_routes';E=W/'reviewed-evidence/warlock_routes';ROOT=W.parent.parent;R=ROOT/'work/Myanmar-Forever-v1.2.29'
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda x:hashlib.sha256(x.encode()).hexdigest() if x is not None else None;fs=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
expectedFiles={'accepted-corrections.json','annotation-exceptions.json','edited.json','pronunciations.json','review-audit.json'}
def candhash():
 assert {p.name for p in C.iterdir() if p.is_file()}==expectedFiles
 return {p.name:fs(p) for p in sorted(C.iterdir()) if p.is_file()}
manifest=read(P/'frozen-artifact-hashes.json')
def frozen():
 assert len(manifest['sha256'])==77
 assert all(fs(P/n)==h for n,h in manifest['sha256'].items())
 return {'result':'PASS','files':77,'manifestSHA256':fs(P/'frozen-artifact-hashes.json')}
beforeFrozen=frozen();candidateBefore=candhash();docBefore=fs(E/'maintained-identity-screen.json');initial=read(D/'warlock_routes.json');assert fs(D/'warlock_routes.json')=='6633cd7732aeadf4d3453ea0b87a25276710ad8b6e319935b381dcd4cfa7895c'
source=read(P/'english-sources.json');prior=read(P/'edited.json');edited=read(C/'edited.json');audit=read(C/'review-audit.json');auditMap={str(z['id']):z for z in audit};initialAudit=read(P/'review-audit.json');accepted=read(C/'accepted-corrections.json');fields=['title','detail','objective','progress','complete']
textIssues=[(str(q['id']),i) for q in initial['quests'] for i in q['issues']];assert len(textIssues)==1
q,issue=textIssues[0];f=issue['field'];assert (q,f)==('4783','progress');assert sha(source[q]['english'][f])==issue['englishSHA256'] and prior[q][f]==issue['old'] and sha(prior[q][f])==issue['reviewedMyanmarSHA256'];assert edited[q][f]==issue['new']==issue['proposedFullField']
expected=copy.deepcopy(prior);expected[q][f]=issue['new'];assert expected==edited
changed=[{'id':int(qi),'field':fi,'priorMyanmarSHA256':sha(prior[qi][fi]),'correctedMyanmarSHA256':sha(edited[qi][fi]),'englishSHA256':sha(source[qi]['english'][fi])} for qi in prior for fi in fields if prior[qi][fi]!=edited[qi][fi]];assert len(changed)==1
assert len(accepted['changes'])==1
for k in ['id','field','priorMyanmarSHA256','correctedMyanmarSHA256','englishSHA256']:assert accepted['changes'][0][k]==changed[0][k]
assert accepted['originalAuthorImmutable'] is True
pron=read(C/'pronunciations.json');expectedPron=read(P/'pronunciations.json');expectedPron.update(initial['pronunciationOverrides']);assert pron==expectedPron and pron['giants']=='ဂျိုင်ယန့်စ်'
maintained=read(W/'maintained-pronunciations.json');assert maintained['sea giants']=='စီး '+pron['giants'];assert read(C/'annotation-exceptions.json')==read(P/'annotation-exceptions.json')=={}
expectedAudit=copy.deepcopy(initialAudit)
a=next(z for z in expectedAudit if str(z['id'])==q)['fields'][f];a['authorEditedSHA256']=a['editedSHA256'];a['authorFinalEditedSHA256']=a['finalEditedSHA256']
for k in ['myanmarSHA256','editedSHA256','finalEditedSHA256']:a[k]=sha(edited[q][f])
assert audit==expectedAudit
# Guarded documentary corrections: exact nine leaves and no unrelated alteration.
authorDoc=read(P/'maintained-identity-screen.json');expectedDoc=copy.deepcopy(authorDoc);docChecks=[]
for x in initial['evidenceIssues']:
 assert x['file']=='maintained-identity-screen.json' and x['authorFileSHA256']==fs(P/x['file'])
 target=expectedDoc
 for k in x['jsonPath'][:-1]:target=target[k]
 assert target[x['jsonPath'][-1]]==x['oldValue'];target[x['jsonPath'][-1]]=x['newValue'];docChecks.append({'jsonPath':x['jsonPath'],'oldValueSHA256':sha(x['oldValue']),'newValueSHA256':sha(x['newValue']),'result':'RESOLVED'})
assert len(docChecks)==9 and read(E/'maintained-identity-screen.json')==expectedDoc
sys.path.insert(0,str(R/'tools'));import build_release as b;from fetch_quest_sources import parse_wowhead
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'));from linguistic_lint import lint
lintIssues=lint(edited,pron,{});assert not lintIssues,lintIssues
fieldChecks=[]
for qi in prior:
 html=(P/(qi+'-wowhead.html')).read_text(encoding='utf8');primary=parse_wowhead(html)
 for fi in fields:
  en=source[qi]['english'][fi];my=edited[qi][fi];rv=auditMap[qi]['fields'][fi]
  assert rv['englishSHA256']==sha(en)
  assert all(rv[k]==sha(my) for k in ['myanmarSHA256','editedSHA256','finalEditedSHA256'])
  assert (en or '').count('\n\n')==(my or '').count('\n\n')
  assert re.findall(r'<[^>]+>',en or '')==re.findall(r'<[^>]+>',my or '')
  if en!=primary[fi]:assert (qi,fi) in [('4786','progress'),('4961','progress')] and source[qi]['references']['sixty']['english'][fi]==en and not primary[fi]
  fieldChecks.append({'id':int(qi),'field':fi,'englishSHA256':sha(en),'priorMyanmarSHA256':sha(prior[qi][fi]),'candidateMyanmarSHA256':sha(my),'state':'corrected-as-proposed' if (qi,fi)==(q,f) else 'byte-identical-to-reviewed-author'})
 b.validate_fields(qi,edited[qi],source[qi],auditMap[qi],set())
# Pure author semantic logic, all original contracts plus recorded meaningful bad controls.
spec=importlib.util.spec_from_file_location('warlock_semantic_candidate_review',P/'semantic_check.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
contracts=read(P/'semantic-contracts.json');identities=read(P/'identity-contracts.json');assert module.validate(edited,source,contracts,identities)
negative=[]
for control in read(D/'warlock_routes-review-checks.json')['negativeControls']:
 z=copy.deepcopy(edited);qi=str(control['id']);fi=control['field'];assert control['originalFragment'] in z[qi][fi];z[qi][fi]=z[qi][fi].replace(control['originalFragment'],control['mutatedFragment'])
 try:module.validate(z,source,contracts,identities)
 except (AssertionError,ValueError):negative.append({'name':control['name'],'result':'REJECTED'});continue
 raise AssertionError('Bad control accepted: '+control['name'])
# Source-bound correction guard supplements the old author contracts, which did not cover giants.
creatureTerms=[('naga','နာဂါ'),('giants','ဂျိုင်ယန့်စ်'),('satyr','စေးတာ'),('Burning Legion','ဘာနင်း လီဂျန်'),('centaur','ဆန်တော')]
for term,phonetic in creatureTerms:assert re.search(r'\b'+re.escape(term)+r'\b',source[q]['english'][f],re.I)
def creature_guard(t):
 for term,phonetic in creatureTerms:assert term+' ('+phonetic+')' in t,(term,'source creature identity/whole pronunciation')
 assert 'သတိမထားရင်' in t and 'ခွန်အားနဲ့ ပရိယာယ်ကိုတင်မကဘဲ စိတ်ရှည်မှုကိုလည်း' in t
 assert t.count('\n\n')==1 and re.findall(r'<[^>]+>',t)==['<name>']
 return True
assert creature_guard(edited[q][f])
extra=[]
for old,new,label in [('giants (ဂျိုင်ယန့်စ်) တွေ','ဧရာမအကောင်ကြီးတွေ','giants identity reduced to generic huge creatures'),('giants (ဂျိုင်ယန့်စ်)','ogres (အိုးဂါစ်)','wrong creature kind replaces giants'),('giants (ဂျိုင်ယန့်စ်)','giants (စီး ဂျိုင်ယန့်စ်)','sea modifier incorrectly included in standalone phonetic'),('centaur (ဆန်တော)','ဧရာမအကောင်ကြီး','another creature identity lost'),('သတိမထားရင်','သတိထားရင်','warning conditional reversed'),('ခွန်အားနဲ့ ပရိယာယ်ကိုတင်မကဘဲ စိတ်ရှည်မှုကိုလည်း','ခွန်အားနဲ့ ပရိယာယ်ကိုပဲ','patience test omitted')]:
 assert old in edited[q][f];bad=edited[q][f].replace(old,new)
 try:creature_guard(bad)
 except AssertionError:extra.append({'name':label,'result':'REJECTED','oldFragment':old,'badFragment':new});continue
 raise AssertionError('Supplemental bad control accepted: '+label)
rootScreenSHA=fs(W/'maintained-identity-screen.json');assert rootScreenSHA=='1a48e575c47c0a5511811fa1fb56bbc947d330e405abe71a560923e4a4a4e620';assert all(x['rootScreenSHA256']==rootScreenSHA for x in initial['maintainedIdentityScreenDispositions'])
# Actual root raw verifier again, with only its final write redirected to this correction receipt.
vp=W/'verify_workers.py';src=vp.read_text(encoding='utf8');needle="(W/filename if len(groups)==3 else W/groups[0]/filename).write_text";assert src.count(needle)==1
patched=src.replace(needle,"(W/'independent-review/warlock_routes-review-correction-raw.json').write_text");oldArgv=sys.argv[:];sys.argv=[str(vp),'warlock_routes'];exec(compile(patched,str(vp),'exec'),{'__file__':str(vp),'__name__':'__main__'});sys.argv=oldArgv
candidateAfter=candhash();assert candidateAfter==candidateBefore;afterFrozen=frozen();docAfter=fs(E/'maintained-identity-screen.json');assert docBefore==docAfter
report={'result':'PASS','partition':'warlock_routes','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'questIDs':20,'fieldSlots':100,'enabledFields':88,'unavailableFields':12,'newFormalHolds':0,'resolvedTextIssues':1,'resolvedDocumentaryIssues':9,'unresolvedIssues':[],'reviewedInitialReportSHA256':fs(D/'warlock_routes.json'),'candidateDirectory':'root-reviewed/warlock_routes','candidateHashesBefore':candidateBefore,'candidateHashesAfter':candidateAfter,'candidateFilesUnchangedDuringReview':True,'authorOriginalFrozenBefore':beforeFrozen,'authorOriginalFrozenAfter':afterFrozen,'authorFilesUnchanged':True,'correctedFields':changed,'fieldChecks':fieldChecks,'conservation':{'expectedNewTextFields':1,'otherSlotsByteIdentical':99,'all12UnavailableNullsPreserved':True,'all20IDsetsAnd100FieldKeysPreserved':True,'annotationExceptionsUnchanged':True,'pronunciationDeltaOnlyApprovedGiants':True,'allCanonicalAuditAliasesMatchCandidate':True,'historicalAuthorHashesExplicitAndPreserved':True},'documentaryEvidence':{'originalFile':'warlock_routes/maintained-identity-screen.json','originalSHA256':fs(P/'maintained-identity-screen.json'),'derivedFile':'reviewed-evidence/warlock_routes/maintained-identity-screen.json','derivedSHA256Before':docBefore,'derivedSHA256After':docAfter,'exactNineLeavesChanged':True,'changes':docChecks},'source':{'englishSourcesSHA256':fs(P/'english-sources.json'),'4783PrimaryHTMLSHA256':fs(P/'4783-wowhead.html'),'4783ProgressEnglishSHA256':sha(source[q]['english'][f]),'4783ProgressPriorMyanmarSHA256':sha(prior[q][f]),'4783ProgressCandidateMyanmarSHA256':sha(edited[q][f]),'allPrimaryReparsed':20,'originalRawSourceProvenanceReverified':True},'sourceAndMyanmarReread':'Entire affected English/Myanmar4783.progress actually reread: five creature/lore groups, hazardous land conditional, speaker admonition, strength/cunning/patience, two paragraphs and name marker intact. Only explicit giants identity restored. Original remaining99slots conserved exactly against the completed100slot review.','phoneticReview':{'term':'giants','wholePhonetic':'ဂျိုင်ယန့်စ်','maintainedSourceTerm':'sea giants','maintainedSourcePhonetic':'စီး ဂျိုင်ယန့်စ်','derivation':'Only sea modifier စီး removed; whole maintained giants plural core retained. No extra adjective, species or sound added.','newPronunciationApproval':'pending native review'},'actualChecks':{'linguisticLint':'PASS','buildReleaseValidateFields':'PASS all20quests/100slots','canonicalSourceAndMyanmarHashes':'PASS all100slots','paragraphsAndMarkers':'PASS','originalSemanticPositiveContracts':58,'originalMeaningfulNegativeControlsReplayed':len(negative),'supplementalCreatureListIdentityPositive':'PASS English/source-bound whole identities and meaning conditions','supplementalMeaningfulNegativeControls':extra,'rootRawVerifierScriptSHA256':fs(vp),'rootRawVerifierSoleChange':'Only final write redirected; all validation logic retained. Original88genuineDeepL mappings checked, correction separately bound through accepted-corrections exact old/new/source hashes.','rootRawVerifierReceipt':'warlock_routes-review-correction-raw.json','rootRawVerifierReceiptSHA256':fs(D/'warlock_routes-review-correction-raw.json')},'rootBroadScreenSHA256':rootScreenSHA,'rootBroadScreenDispositions':'All33rows/40terms remain valid with unchanged bound fields; affected4783.progress was a manual supplemental identity finding outside those root rows.','sourcePins':read(W/'upstream-reference.json'),'scopePreserved':{'inheritedHolds':95,'511ProgressHold':'unchanged','honorificCapability':'1274 only','98517Fill':'outside partition'},'pending':{'nativeMyanmarProofreading':'pending','newPronunciationApproval':'pending','currentLiveForeverVerification':'not tested','controllerHardwareVerification':'not tested'}}
(D/'warlock_routes-correction-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps({'result':'PASS','resolvedTextIssues':1,'resolvedDocumentaryIssues':9,'conservedOtherSlots':99,'originalNegativeControls':len(negative),'supplementalNegativeControls':len(extra),'correctionReviewSHA256':fs(D/'warlock_routes-correction-review.json')},ensure_ascii=False))
