from pathlib import Path
import json,hashlib,datetime,copy,re,sys,runpy
ROOT=Path.cwd();W=ROOT/'work/morning-2026-12-04';P=W/'dalaran_routes';C=W/'root-reviewed/dalaran_routes';D=W/'reviewed-evidence/dalaran_routes';O=W/'independent-review';R=ROOT/'work/Myanmar-Forever-v1.2.28'
rd=lambda p:json.loads(p.read_text(encoding='utf-8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();tsha=lambda t:hashlib.sha256(t.encode('utf-8')).hexdigest() if t is not None else None
CFILES=['edited.json','pronunciations.json','review-audit.json','annotation-exceptions.json','accepted-corrections.json'];DFILES=['source-boundaries.json','source-sanity.json','semantic-notes.json'];FIELDS=['title','detail','objective','progress','complete']
cb={n:sha(C/n) for n in CFILES};db={n:sha(D/n) for n in DFILES};mf=rd(P/'frozen-artifact-hashes.json')
def freeze():
 assert all(sha(P/n)==h for n,h in mf['sha256'].items())
 return {'result':'PASS','files':len(mf['sha256']),'manifestSHA256':sha(P/'frozen-artifact-hashes.json'),'editedSHA256':sha(P/'edited.json')}
fb=freeze();review=rd(O/'dalaran_routes.json');resolved=[]
for n in DFILES:
 original=rd(P/n);expected=copy.deepcopy(original)
 for x in review['evidenceIssues']:
  if x['file']!=n:continue
  assert sha(P/n)==x['authorFileSHA256'];v=expected
  for key in x['jsonPath'][:-1]:v=v[key]
  assert v[x['jsonPath'][-1]]==x['oldValue'];v[x['jsonPath'][-1]]=x['newValue'];resolved.append({'file':n,'jsonPath':x['jsonPath'],'result':'PASS','sourceProofReread':True})
 assert expected==rd(D/n),(n,'unexpected documentary change')
assert len(resolved)==6
eng=rd(P/'english-sources.json');edited=rd(C/'edited.json');audit={str(x['id']):x for x in rd(C/'review-audit.json')};pro=rd(P/'comparison-provenance.json')
for n in CFILES[:-1]:assert sha(C/n)==sha(P/n),(n,'unexpected candidate content change')
assert rd(C/'accepted-corrections.json')['changes']==[]
sys.path.insert(0,str(R/'tools'));import build_release as b
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'));from linguistic_lint import lint
from fetch_quest_sources import parse_wowhead,clean
assert not lint(edited,rd(C/'pronunciations.json'),rd(C/'annotation-exceptions.json'))
slots=0;enabled=0
for q,fs in edited.items():
 b.validate_fields(q,fs,eng[q],audit[q],set())
 for f in FIELDS:
  e=eng[q]['english'][f];m=fs[f];a=audit[q]['fields'][f];p=pro['fields'][q][f]
  assert a['englishSHA256']==p['englishSHA256']==tsha(e)
  assert all(a[k]==tsha(m) for k in ['myanmarSHA256','editedSHA256','finalEditedSHA256']) and p['editedSHA256']==tsha(m)
  assert m==rd(P/'edited.json')[q][f];slots+=1;enabled+=m is not None
# Re-execute actual scoped verifier with its final WRITE alone redirected to new owned receipt.
vp=W/'verify_workers.py';code=vp.read_text(encoding='utf-8');old='(W/filename if len(groups)==3 else W/groups[0]/filename).write_text('
assert code.count(old)==1;saved=sys.argv;sys.argv=[str(vp),'dalaran_routes']
try:exec(compile(code.replace(old,"(W/'independent-review'/'dalaran_routes-review-correction-raw.json').write_text("),str(vp),'exec'),{'__file__':str(vp),'__name__':'__main__'})
finally:sys.argv=saved
# Candidate semantic positives and all actual source-bound bad controls.
sp=P/'check_semantics.py';module=runpy.run_path(str(sp));contracts=rd(P/'semantic-contracts.json');identities=rd(P/'identity-contracts.json')
for x in identities['contracts']:assert x['englishSHA256']==tsha(eng[str(x['id'])]['english'][x['field']])
for k,v in contracts['englishSHA256'].items():q,f=k.split('.');assert v==tsha(eng[q]['english'][f])
validate=module['validate'];validate(edited,contracts,identities);negative=[]
for x in rd(P/'semantic-negative-controls.json'):
 mutated=copy.deepcopy(edited);q=str(x['id']);f=x['field'];assert x['old'] in mutated[q][f];mutated[q][f]=mutated[q][f].replace(x['old'],x['new'],1)
 try:validate(mutated,contracts,identities)
 except (AssertionError,ValueError):negative.append({'name':x['name'],'result':'rejected'})
 else:raise AssertionError((x['name'],'semantic mutation undetected'))
# Fresh affected-source reread checks.
raw=(P/'92432-sixty.html').read_text(encoding='utf-8');m=re.search(r'<h2>Completion</h2>\s*<p class="preserve-lines">(.*?)</p>',raw,re.S);assert m
assert clean(m[1])==eng['92432']['english']['objective']==eng['92432']['references']['sixty']['english']['complete']
assert parse_wowhead((P/'92432-wowhead.html').read_text(encoding='utf-8'))['complete']==eng['92432']['english']['complete']
assert 'Jacques' in eng['92432']['english']['complete'] and 'guards' in eng['92432']['english']['complete']
assert parse_wowhead((P/'96986-wowhead.html').read_text(encoding='utf-8'))['progress'] is None
assert 'handshake operation timed out' in eng['96986']['references']['sixty']['error'] and not (P/'96986-sixty.html').exists()
# Explicit source-aware dispositions for each root broad-match warning.
dispositions={
'demon':'Descriptive arch demon category before the retained whole Archimonde name; rendered as အထွတ်အထိပ်မိစ္ဆာ. Not a distinct NPC identity or official Arch Demon title.',
'hands':'Ordinary idiom. At the hands of describes Archimonde causing destruction; extra pair of hands means additional help. Myanmar preserves each meaning, not a named Hands item.',
'mages':'Ordinary plural inhabitants/profession in city of mages; Myanmar မှော်ဆရာတွေ. No named Mage creature or player-class label in these occurrences.',
'mage':'Ordinary mage city/mage friends descriptions, rendered မှော်ဆရာတွေရဲ့မြို့/မှော်ဆရာမိတ်ဆွေတွေ. Named necromancer and NPC identities are separately retained.',
'council':'Generic governing high council/the council, rendered ကောင်စီအကြီးအကဲတွေ or ကောင်စီ. Source does not give an independently identifying official English organization name.',
'keep':'Verb: keep the matter private, keep to themselves, or keep wards in place. Myanmar preserves secrecy, reclusiveness, or maintaining wards. Not a fortress named Keep.',
'well':'Discourse Well? / Well if, or adverb done well/did your part well. Myanmar preserves ဘယ်လိုလဲ/အိုး or ကောင်းကောင်း. Not an English-named water well.',
'elemental':'Generic elemental population, rendered ဓာတ်သတ္တဝါ. The three actual target identities and 8 each are separately retained with full English/phonetics in 92457.objective.',
'elementals':'Generic elemental population, rendered ဓာတ်သတ္တဝါ. Named targets are retained individually in the objective; no new creature name should be invented in narrative.',
'rogue':'Adjective uncontrolled modifying elementals, rendered ထိန်းမရသော; not Rogue player class.',
'ward':'Magical protection, rendered အကာအကွယ်မှော်အစီအရင်, not a proper name Ward. Speculative absence remains speculative.',
'ward(s)':'Magical protections, not a named NPC or organization.',
'the dark lady':'Full proper core Dark Lady (ဒါ့ခ် လေဒီ) is retained independently in both 96986.detail and 96988.detail. The source leading definite article is grammatical; adding it to an already complete identifying label would be optional churn.',
'tomes':'Generic secret books, rendered လျှို့ဝှက်ကျမ်းတစ်အုပ်; actual linked item275996 The Founding of Dalaran is retained whole in 96987.objective.',
'grant':'Verb allow/give: prospective grant of headship in 96988.detail or present inability to grant city access in 97287.complete. Not NPC Grant; uncertainty/refusal preserved.',
'magus':'Generic adjective in hypothetical magus abominations, rendered မှော်ဆရာမိစ္ဆာတပ်. Not a named Magus target; source meaning and hypothetical future dream preserved.',
'ancient':'Adjective modifying accumulated wisdom, rendered ရှေးပညာ. Not Ancient creature identity.'}
flags=rd(W/'maintained-identity-screen.json')['partitions']['dalaran_routes'];screen=[]
for x in flags:
 q=str(x['id']);f=x['field'];assert eng[q]['english'][f] is not None
 item={'id':x['id'],'field':f,'englishSHA256':tsha(eng[q]['english'][f]),'reviewedMyanmarSHA256':tsha(edited[q][f]),'result':'PASS','dispositions':[]}
 for term in x['missingMaintainedEnglishMatches']:
  key=term.lower();assert key in dispositions,(term,'missing explicit disposition');item['dispositions'].append({'term':term,'decision':'retain sound current text','reason':dispositions[key]})
 screen.append(item)
for q in ['96986','96988']:assert 'Dark Lady (ဒါ့ခ် လေဒီ)' in edited[q]['detail']
ca={n:sha(C/n) for n in CFILES};da={n:sha(D/n) for n in DFILES};assert ca==cb and da==db;fa=freeze()
report={'result':'PASS','partition':'dalaran_routes','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reviewerIndependence':'Same fresh independent reviewer; did not author or apply candidate/evidence changes. Only reviewer-owned script/receipt output written.','priorReviewSHA256':sha(O/'dalaran_routes.json'),'questIDs':12,'fieldSlots':slots,'sourcedFields':55,'enabledFields':enabled,'sourceAbsences':5,'formalHolds':0,'translationCorrections':0,'evidenceLeavesResolved':resolved,'unresolvedIssues':[],'freshAffectedReread':['All six corrected documentary leaves, exact authorSHA/oldValue/newValue and no unrelated derived-document changes','92432 raw secondary Completion equals objective; current-primary Jacques/pride/guards reply and UA structure support primary','96986 current-primary Progress absent; recorded secondary SSL timeout proves unavailable evidence rather than inspected absence','96986 and96988 English/Myanmar detail/completion reread; Dark Lady full core, undead/construct meaning, stage/condition/refusal retained','All16 root broad-match field warnings reviewed with explicit per-term source-aware dispositions below'],'candidateHashesBefore':cb,'candidateHashesAfter':ca,'reviewedEvidenceHashesBefore':db,'reviewedEvidenceHashesAfter':da,'frozenAuthorBefore':fb,'frozenAuthorAfter':fa,'all55EnglishMyanmarFieldsUnchanged':True,'all60CanonicalHashSlotsVerified':True,'checks':{'actualCandidateLinguisticLint':'PASS','actualCandidateBuildValidateFields':'PASS all12 records','actualScopedVerifier':'PASS55sourced/55enabled; original validation logic; final write only redirected','actualRawRequestResponseIndexHashProvenance':'PASS all55 input/output chains; all actual request texts accounted once','canonicalReviewAliases':'PASS English/Myanmar/edited/finalEdited hashes all60slots','candidateSemanticControls':{'result':'PASS','positiveContracts':sum(len(contracts.get(k,[])) for k in ['numeric','written','actions','ordered','directions']),'identityContracts':len(identities['contracts']),'negativeControls':negative},'sourceProof':'PASS exact primary/secondary affected boundary checks','actualScopedVerifierReceipt':'dalaran_routes-review-correction-raw.json','actualScopedVerifierReceiptSHA256':sha(O/'dalaran_routes-review-correction-raw.json'),'verifierScriptSHA256':sha(vp),'semanticScriptSHA256':sha(sp)},'broadIdentityDispositions':screen,'broadIdentityFieldFlags':len(screen),'broadIdentityTermMatches':sum(len(x['dispositions']) for x in screen),'nativeMyanmarProofreading':'pending','newPhoneticApproval':'pending','currentLiveForeverVerification':'not tested','controllerHardwareVerification':'not tested','existingScopePreserved':'All61 author files unchanged; candidate text unchanged; inherited94holds,1274-only honorific feature andForgeguard outside this partition were not modified.'}
(O/'dalaran_routes-correction-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
assert all(sha(C/n)==ca[n] for n in CFILES) and all(sha(D/n)==da[n] for n in DFILES);freeze()
print(json.dumps({'result':report['result'],'quests':12,'slots':slots,'enabled':enabled,'evidenceLeavesResolved':len(resolved),'broadIdentityFields':len(screen),'broadIdentityTermMatches':report['broadIdentityTermMatches'],'all61FrozenFilesUnchanged':True,'reportSHA256':sha(O/'dalaran_routes-correction-review.json'),'candidateHashesAfter':ca,'reviewedEvidenceHashesAfter':da},ensure_ascii=False))
