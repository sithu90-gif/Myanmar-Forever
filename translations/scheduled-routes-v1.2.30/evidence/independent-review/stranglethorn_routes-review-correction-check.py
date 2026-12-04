import json,hashlib,copy,sys,re,datetime
from pathlib import Path
P=Path.cwd();W=P/'work/morning-2026-12-05';D=W/'stranglethorn_routes';C=W/'root-reviewed/stranglethorn_routes';O=W/'independent-review';V=W/'reviewed-evidence/stranglethorn_routes';R=P/'work/Myanmar-Forever-v1.2.30'
load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();th=lambda t:hashlib.sha256(t.encode()).hexdigest() if t is not None else None
write=lambda n,j:(O/n).write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
names=['edited.json','pronunciations.json','review-audit.json','annotation-exceptions.json','accepted-corrections.json'];before={n:sha(C/n) for n in names};assert set(x.name for x in C.iterdir() if x.is_file())==set(names)
freeze=load(D/'frozen-artifact-hashes.json');fb={n:sha(D/n) for n in freeze['sha256']};assert fb==freeze['sha256'] and len(fb)==68;assert sha(D/'frozen-artifact-hashes.json')=='21859d96f42f60a1c25b31a10d487fe99dc6ad418ebc4e0d97ef96ef29f50cc2'
review=load(O/'stranglethorn_routes.json');assert sha(O/'stranglethorn_routes.json')=='87a8e064e1dbb1a4cacff4e0bf3d42d9d92b81d2d4ae1cdaba694c15cf3b4d9c'
E=load(D/'english-sources.json');A=load(D/'edited.json');M=load(C/'edited.json');audit=load(C/'review-audit.json');pron=load(C/'pronunciations.json');exceptions=load(C/'annotation-exceptions.json');prov=load(D/'comparison-provenance.json');F=['title','detail','objective','progress','complete'];accepted=load(C/'accepted-corrections.json')['changes'];issues=[i for q in review['quests'] for i in q['issues']];expected={(str(i['id']),i['field']) for i in issues};assert len(expected)==4
changed={(q,f) for q,fs in M.items() for f,t in fs.items() if t!=A[q][f]};assert changed==expected;assert sum(M[q][f]==A[q][f] for q in M for f in F)==71
assert len(accepted)==4 and {(str(x['id']),x['field']) for x in accepted}==expected
resolved=[]
for issue in issues:
 q=str(issue['id']);f=issue['field'];assert issue['old']==A[q][f] and issue['proposedFullField']==M[q][f];assert th(E[q]['english'][f])==issue['englishSHA256'];assert th(A[q][f])==issue['reviewedMyanmarSHA256']
 a=next(x for x in accepted if str(x['id'])==q and x['field']==f);assert a['englishSHA256']==issue['englishSHA256'] and a['priorMyanmarSHA256']==th(A[q][f]) and a['correctedMyanmarSHA256']==th(M[q][f])
 resolved.append({'id':int(q),'field':f,'fieldsReviewed':['entire English field','entire corrected Myanmar field','source boundaries/tables/aliases','voice/conditions/identities/paragraphs/markers'],'englishSHA256':th(E[q]['english'][f]),'priorMyanmarSHA256':th(A[q][f]),'correctedMyanmarSHA256':th(M[q][f]),'result':'RESOLVED','sourceHTMLSHA256':sha(D/(q+'-wowhead.html'))})
maint=load(W/'maintained-pronunciations.json');assert pron['Library Scrip']==maint['library scrip']=='လိုင်ဘရီ စခရစ်ပ်';oldpron=load(D/'pronunciations.json');assert {k for k in pron if k not in oldpron}=={'Library Scrip'};assert all(pron[k]==v for k,v in oldpron.items());assert exceptions==load(D/'annotation-exceptions.json')
sys.path.insert(0,str(R/'tools'));import build_release as b
from fetch_quest_sources import parse_wowhead
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'));from linguistic_lint import lint
assert not lint(M,pron,exceptions);aliases=0;hashes={}
for row in audit:
 q=str(row['id']);assert set(row['fields'])==set(F)
 b.validate_fields(q,M[q],E[q],row,set())
 primary=parse_wowhead((D/(q+'-wowhead.html')).read_text(encoding='utf8'));assert primary==E[q]['references']['wowhead']['english']
 for f in F:
  en=E[q]['english'][f];my=M[q][f];ev=row['fields'][f];assert ev['englishSHA256']==th(en)
  for key,v in ev.items():
   if key.casefold() in {'editedsha256','finaleditedsha256','myanmarsha256','readfinaleditedsha256','readmyanmarsha256'}:assert v==th(my),(q,f,key);aliases+=1
  # Author provenance remains historical; guarded corrections bridge it to the final candidate exactly.
  pv=prov['fields'][q][f];assert pv['englishSHA256']==th(en) and pv['editedSHA256']==th(A[q][f])
  if (q,f) not in expected:assert pv['editedSHA256']==th(my)
  if en:
   assert len(en.split('\n\n'))==len(my.split('\n\n'));assert re.findall(r'\d+',en)==re.findall(r'\d+',my);assert sorted(re.findall(r'<(?:name|class|race)>',en))==sorted(re.findall(r'<(?:name|class|race)>',my))
  else:assert my is None
  hashes[q+'.'+f]={'englishSHA256':th(en),'candidateMyanmarSHA256':th(my),'authorMyanmarSHA256':th(A[q][f]),'changed':(q,f) in expected}
# Actual original source/raw verifier; its sole change is redirecting its final report to this owned correction receipt.
vp=W/'verify_workers.py';code=vp.read_text(encoding='utf8');old='(W/filename if len(groups)==3 else W/groups[0]/filename).write_text';assert code.count(old)==1;code=code.replace(old,"(W/'independent-review'/'stranglethorn_routes-review-correction-raw.json').write_text");sys.argv=[str(vp),'stranglethorn_routes'];exec(compile(code,str(vp),'exec'),{'__file__':str(vp),'__name__':'__main__'})
# Repeat every original source-semantic positive and meaningful bad control on the actual corrected candidate in memory.
sp=D/'verify_semantics.py';code=sp.read_text(encoding='utf8');assert code.count("M=load('edited.json')")==1;code=code.replace("M=load('edited.json')",'M=CANDIDATE');assert code.count("(D/'semantic-check-receipt.json').write_text")==1;code=code.replace("(D/'semantic-check-receipt.json').write_text","(D.parent/'independent-review'/'stranglethorn_routes-review-correction-semantic.json').write_text");exec(compile(code,str(sp),'exec'),{'__file__':str(sp),'__name__':'__main__','CANDIDATE':M})
controls=[]
for contract in review['supplementalSourceBoundIdentityProposals']+review['supplementalSourceBoundSemanticProposals']:
 q=str(contract['id']);f=contract['field'];assert th(E[q]['english'][f])==contract['englishSHA256'];assert sha(D/contract['sourceFile'])==contract['sourceHTMLSHA256'];assert th(M[q][f])==contract['proposedMyanmarSHA256'];assert all(t.casefold() in E[q]['english'][f].casefold() for t in contract['englishTerms'])
 good=lambda text:all(t in text for t in contract['terms']) and not any(t in text for t in contract.get('forbidden',[]))
 assert good(M[q][f]) and not good(A[q][f]);controls.append({'id':int(q),'field':f,'englishSHA256':th(E[q]['english'][f]),'correctedMyanmarSHA256':th(M[q][f]),'candidatePositive':'PASS','originalAuthorBadControl':'REJECTED','badControlMyanmarSHA256':th(A[q][f]),'badControlDescription':contract['negativeControl']['description'],'sourceHTMLSHA256':contract['sourceHTMLSHA256']})
# Documentary derived copies differ only in the two exact approved leaves.
def diffs(a,b,path=()):
 if type(a)!=type(b):return [path]
 if isinstance(a,dict):
  assert set(a)==set(b);return [x for k in a for x in diffs(a[k],b[k],path+(k,))]
 if isinstance(a,list):
  assert len(a)==len(b);return [x for k in range(len(a)) for x in diffs(a[k],b[k],path+(k,))]
 return [] if a==b else [path]
docs=[]
for fix in review['evidenceIssues']:
 n=fix['file'];assert sha(D/n)==fix['authorFileSHA256'];a=load(D/n);z=load(V/n);path=tuple(fix['jsonPath']);assert diffs(a,z)==[path]
 old=a;new=z
 for k in path:old=old[k];new=new[k]
 assert old==fix['oldValue'] and new==fix['newValue'];docs.append({'file':n,'jsonPath':list(path),'authorSHA256Before':sha(D/n),'derivedSHA256Before':sha(V/n),'derivedSHA256After':sha(V/n),'result':'PASS exact guarded leaf only','sourceEvidence':fix['sourceEvidence']})
# Repeat source/table/alias facts that motivated the four corrections.
B=load(D/'source-boundaries.json');assert 'Library Scrip (1)' in B['578']['objectiveTableLabels'];assert 'Bag of Water Elemental Bracers (Provided) (1)' in B['602']['objectiveTableLabels'];assert load(W/'metadata.json')['578']['S']['11']==3898 and load(W/'metadata.json')['602']['S']['11']==3960
sourcechecks=[]
for q,f in sorted(expected):
 h=sha(D/(q+'-wowhead.html'));assert h==E[q]['sourceHTMLSHA256'];sec=E[q]['references']['sixty'];assert q=='602' or sec['english'][f]==E[q]['english'][f]
 sourcechecks.append({'id':int(q),'field':f,'sourceFile':q+'-wowhead.html','sourceHTMLSHA256':h,'englishSHA256':th(E[q]['english'][f]),'aliases':B[q]['aliases'],'tableLabels':B[q]['objectiveTableLabels'],'sourceDisposition':'602 secondary timeout; primary full and sufficient' if q=='602' else 'Primary and secondary English entire affected field agree'})
# The root broad screen is unchanged; bind all12 rows and15 terms to final candidate field hashes.
assert sha(W/'maintained-identity-screen.json')==review['maintainedIdentityScreenSHA256'];dispositions=copy.deepcopy(review['maintainedIdentityScreenDispositions'])
for row in dispositions:
 q=str(row['id']);f=row['field'];row['authorReviewedMyanmarSHA256']=row['reviewedMyanmarSHA256'];row['reviewedMyanmarSHA256']=th(M[q][f]);assert row['englishSHA256']==th(E[q]['english'][f]);row['correctionDisposition']='Source-aware ordinary-word/short-reference dispositions remain valid after the approved corrections.'
after={n:sha(C/n) for n in names};fa={n:sha(D/n) for n in freeze['sha256']};assert before==after and fb==fa==freeze['sha256'];assert len(after)==5
report={'result':'PASS','partition':'stranglethorn_routes','reviewType':'Fresh independent affected correction rereview following guarded root application','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'originalReviewSHA256':sha(O/'stranglethorn_routes.json'),'questIDs':15,'fieldSlots':75,'affectedFullFieldsActuallyReread':resolved,'resolvedIssues':len(resolved),'remainingIssues':[],'otherSlotsConserved':71,'candidateHashesBefore':before,'candidateHashesAfter':after,'frozenManifestSHA256':sha(D/'frozen-artifact-hashes.json'),'frozenAuthorHashesBefore':fb,'frozenAuthorHashesAfter':fa,'documentaryCorrectionChecks':docs,'sourceChecks':sourcechecks,'sourceArtifactHashes':{n:sha(D/n) for n in ['english-sources.json','source-boundaries.json','comparison-provenance.json','fetched.json']},'all75CandidateFieldHashes':hashes,'canonicalHashAliasesChecked':aliases,'checks':{'actualLinguisticLint':'PASS all15 candidate quests','actualBuildReleaseValidateFields':'PASS all75slots','actualSharedRawProvenanceVerifier':'PASS73 authentic request/response/index chains and all source slots; final write redirected only; author edited hashes bridged to4 exact candidate corrections','actualAuthorSemanticLogicOnCandidate':'PASS50 positives and41 meaningful bad controls; candidate supplied in memory; only report output redirected','additionalSourceBoundContracts':controls,'paragraphsDigitsMarkersStates':'PASS73 available/2unavailable/0formalholds','unchanged71Slots':'PASS exact Unicode equality to frozen author fields','candidateReadOnly':'PASS five file hashes unchanged during review','frozenAuthorIntegrity':'PASS68files unchanged before and after','documentaryLeaves':'PASS2 only in root-derived evidence copies'},'rawProvenanceReceipt':{'file':'stranglethorn_routes-review-correction-raw.json','sha256':sha(O/'stranglethorn_routes-review-correction-raw.json')},'semanticReceipt':{'file':'stranglethorn_routes-review-correction-semantic.json','sha256':sha(O/'stranglethorn_routes-review-correction-semantic.json')},'maintainedIdentityScreenSHA256':sha(W/'maintained-identity-screen.json'),'maintainedIdentityScreenDispositions':dispositions,'pronunciationDisposition':'Library Scrip whole case alias exactly uses released library scrip core လိုင်ဘရီ စခရစ်ပ်; all other pronunciations unchanged. No new native approval inferred.','bilingualRereadNotes':{'578.detail':'Entire corrected field reread: rumor/could-be opening, optional library investigation, named Library Scrip3898 and whole Stormwind Library identity, Gazban question all preserve source. Reward table is correctly distinguished from Provided.','602.objective':'Whole single Bag of Water Elemental Bracers3960 delivered to full Archmage Ansirem Runeweaver in Dalaran; proper names and whole phonetics intact. Does not request six separate bracers from601.','603.detail':'Entire corrected field reread: explicitly the Stone’s power amplified through an altar focal point; overpowering/disruption, ancient dagger, little problem, willful daughter and pirate destination retained.','95770.detail':'Entire corrected field reread: not-wrong-place negative, possible overlooked detail, uncertain younger memory, heard naga presence and lure inquiry preserved. Westward search followed by unconditional return/report; no added news-success gate.'},'upstream':load(W/'upstream-reference.json'),'pending':{'nativeMyanmarProofreading':'pending','newPronunciationApproval':'pending','currentLiveForeverVerification':'not tested','controllerHardwareVerification':'not tested'},'scope':'Only this owned correction review script/receipts/report written; no author, candidate, product, Git, state or shared root mutations. Root package/integration validation remains separate.'}
write('stranglethorn_routes-correction-review.json',report)
print(json.dumps({'result':'PASS','resolvedFields':len(resolved),'otherSlotsConserved':71,'canonicalAliases':aliases,'candidateFiles':len(after),'originalBadControlsRejected':len(controls),'frozenFiles':len(fa),'reportSHA256':sha(O/'stranglethorn_routes-correction-review.json')}))
