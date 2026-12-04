import json,sys,re,hashlib,datetime
from pathlib import Path
O=Path(__file__).resolve().parent;W=O.parent;P=W/'desolace_routes';C=W/'root-reviewed/desolace_routes';ROOT=W.parents[1];R=ROOT/'work/Myanmar-Forever-v1.2.28'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def ts(t):return hashlib.sha256(t.encode()).hexdigest() if t is not None else None
def save(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
names=['edited.json','pronunciations.json','review-audit.json','annotation-exceptions.json','accepted-corrections.json'];copied=names[:4];before={n:sha(C/n) for n in names};manifest=read(P/'frozen-artifact-hashes.json');frozenBefore={n:sha(P/n) for n in manifest['sha256']};assert frozenBefore==manifest['sha256'];assert len(frozenBefore)==78
assert set(p.name for p in C.glob('*.json'))==set(names)
review=read(O/'desolace_routes.json');assert review['result']=='PASS' and review['requiredFieldCorrections']==review['requiredDocumentaryCorrections']==0
for n in copied:assert (C/n).read_bytes()==(P/n).read_bytes(),(n,'Candidate differs from independently reviewed author')
accepted=read(C/'accepted-corrections.json');assert accepted['changes']==[] and accepted['originalAuthorImmutable'] is True
sys.path.insert(0,str(R/'tools'));import build_release as b
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'));from linguistic_lint import lint
my=read(C/'edited.json');en=read(P/'english-sources.json');audit={str(x['id']):x for x in read(C/'review-audit.json')};pron=read(C/'pronunciations.json');exceptions=read(C/'annotation-exceptions.json');holds=read(P/'held-fields.json');prov=read(P/'comparison-provenance.json');prior={str(x['id']):x for x in review['quests']};fields=['title','detail','objective','progress','complete'];slots=[]
assert not lint(my,pron,exceptions)
for q,values in my.items():
 b.validate_fields(q,values,en[q],audit[q],{(str(x['id']),x['field']) for x in holds})
 for f in fields:
  eh=ts(en[q]['english'][f]);mh=ts(values[f]);r=audit[q]['fields'][f];assert r['englishSHA256']==eh
  assert all(r[k]==mh for k in ['myanmarSHA256','editedSHA256','finalEditedSHA256']);assert prov['fields'][q][f]['englishSHA256']==eh and prov['fields'][q][f]['editedSHA256']==mh
  assert prior[q]['fieldReview'][f]['englishSHA256']==eh and prior[q]['fieldReview'][f]['reviewedMyanmarSHA256']==mh
  slots.append({'id':int(q),'field':f,'englishSHA256':eh,'reviewedMyanmarSHA256':mh,'candidateMyanmarSHA256':mh,'sourcePresent':en[q]['english'][f] is not None})
assert len(slots)==90 and sum(x['sourcePresent'] for x in slots)==87
# Actual original verifier: only four candidate read destinations and final receipt I/O are redirected. All assertions remain unchanged.
vp=W/'verify_workers.py';code=vp.read_text(encoding='utf-8');needle='(W/filename if len(groups)==3 else W/groups[0]/filename)';replacement="(W/'independent-review'/'desolace_routes-review-candidate-raw.json')";assert code.count(needle)==1
originalRead=b.read
def candidateRead(path):
 path=Path(path)
 if path.parent.resolve()==P.resolve() and path.name in copied:return originalRead(C/path.name)
 return originalRead(path)
b.read=candidateRead;argv=sys.argv[:];sys.argv=[str(vp),'desolace_routes']
try:exec(compile(code.replace(needle,replacement),str(vp),'exec'),{'__name__':'__main__','__file__':str(vp)})
finally:b.read=originalRead;sys.argv=argv
raw=read(O/'desolace_routes-review-candidate-raw.json');assert raw['result']=='PASS' and raw['sourcedFields']==raw['enabledFields']==87
# Actual source-bound semantic suite against the candidate text. Regenerated contract outputs must equal frozen inputs; receipt redirected.
sp=P/'check_semantics.py';code=sp.read_text(encoding='utf-8');readline="def read(n):return json.loads((P/n).read_text(encoding='utf-8'))";saveline="def save(n,v):(P/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\\n',encoding='utf-8',newline='\\n')";assert code.count(readline)==code.count(saveline)==1
readreplacement='def read(n):return candidate_read(n)'
savereplacement="def save(n,v):\n if n=='semantic-controls-receipt.json':\n  (P.parent/'independent-review'/'desolace_routes-review-candidate-semantic-controls.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\\n',encoding='utf-8',newline='\\n')\n else: assert read(n)==v,(n,'regenerated contract differs')"
def candidate_read(n):return read((C if n in copied else P)/n)
exec(compile(code.replace(readline,readreplacement).replace(saveline,savereplacement),str(sp),'exec'),{'__name__':'__main__','__file__':str(sp),'candidate_read':candidate_read})
sem=read(O/'desolace_routes-review-candidate-semantic-controls.json');assert sem['result']=='PASS' and sem['positiveContracts']==52 and len(sem['negativeControls'])==12
# Repeat independently selected source-bound condition and quantity controls on actual candidate strings.
def independently_check(d):
 for q,f,needles in [(1367,'detail',['Magram','သူတို့ရန်သူ Gelkis','ရွေးချယ်ရင်','Warug','အရှေ့တောင်ဘက်']),(1368,'detail',['Gelkis','အမုန်းဆုံးပြိုင်ဘက် Magram','ရွေးချယ်ရင်','Uthek the Wise','အနောက်တောင်ဘက်']),(1386,'objective',['Kolkar Centaurs (ကော်လ်ကာ ဆန်တောစ်) 12','Kolkar Scouts (ကော်လ်ကာ စကောက်တ်စ်) 12','Kolkar Maulers (ကော်လ်ကာ မောလာစ်) 6']),(5741,'detail',['ကောလာဟလ','ဒဏ္ဍာရီအရ','မပေးရဘူး','ထိပ်ပေါ်မှာ']),(97265,'complete',['လှည့်လည်နေသရွေ့','အရဲမစွန့်နိုင်ဘူး','သူ့လက်ထဲမှာ','သေခြင်းတောင် ထွက်ပေါက် ဖြစ်မှာ မဟုတ်ဘူး'])]:assert all(n in d[str(q)][f] for n in needles),(q,f)
independently_check(my);negatives=[]
for label,q,f,old,new in [('Magram choice wrong enemy',1367,'detail','သူတို့ရန်သူ Gelkis','သူတို့ရန်သူ Magram'),('Gelkis choice wrong spokesman',1368,'detail','Uthek the Wise','Warug'),('same digit inventory Scouts/Maulers reversed',1386,'objective','Kolkar Scouts (ကော်လ်ကာ စကောက်တ်စ်) 12 ကောင်နှင့် Kolkar Maulers (ကော်လ်ကာ မောလာစ်) 6','Kolkar Scouts (ကော်လ်ကာ စကောက်တ်စ်) 6 ကောင်နှင့် Kolkar Maulers (ကော်လ်ကာ မောလာစ်) 12'),('rumor made certainty',5741,'detail','ကောလာဟလ','အတည်ပြုချက်'),('soulstone death negation reversed',97265,'complete','သေခြင်းတောင် ထွက်ပေါက် ဖြစ်မှာ မဟုတ်ဘူး','သေခြင်းက ထွက်ပေါက် ဖြစ်မှာပဲ')]:
 d=json.loads(json.dumps(my));assert old in d[str(q)][f];d[str(q)][f]=d[str(q)][f].replace(old,new)
 try:independently_check(d)
 except AssertionError:negatives.append({'label':label,'id':q,'field':f,'result':'REJECTED'})
 else:raise AssertionError((label,'bad control incorrectly passed'))
after={n:sha(C/n) for n in names};assert before==after;frozenAfter={n:sha(P/n) for n in manifest['sha256']};assert frozenBefore==frozenAfter==manifest['sha256']
result={'result':'PASS','title':'No-changes candidate verification','partition':'desolace_routes','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reviewer':'Same fresh independent reviewer who did not author this partition; follow-up conservation and actual-candidate integrity check','originalIndependentReview':'PASS','originalIndependentReviewSHA256':sha(O/'desolace_routes.json'),'questIDs':18,'fieldSlots':90,'sourcedFields':87,'enabledFields':87,'formalHolds':0,'unavailableFields':[[1361,'progress'],[1362,'progress'],[97265,'progress']],'textCorrectionsApplied':0,'evidenceCorrectionsApplied':0,'candidateFourCopiedFilesByteIdenticalToReviewedOriginals':True,'acceptedCorrectionsEmpty':True,'candidateHashesBefore':before,'candidateHashesAfter':after,'fieldSlotHashes':slots,'actualCandidateChecks':{'linguisticLint':'PASS','validate_fields':'PASS all18quest records','canonical90SlotEnglishMyanmarEditedFinalAuditAndProvenanceHashes':'PASS','rawRequestResponseIndexSourceHashes':'PASS87actualfields, once each, source reparse unchanged','scopedVerifier':'Actual verify_workers.py desolace_routes executed; four candidate read paths and final receipt I/O redirected; all validation assertions unchanged','sourceBoundSemanticSuite':'PASS52positivecontracts and12meaningfulnegativecontrols against candidate','independentAdditionalNegativeControls':negatives,'bilingualReviewConservation':'All90slot hashes exact against prior genuinely read English/Myanmar independent review; no changed fields requiring a new translation pass'},'receiptSHA256':{n:sha(O/n) for n in ['desolace_routes-review-candidate-raw.json','desolace_routes-review-candidate-semantic-controls.json']},'checkScriptSHA256':sha(Path(__file__)),'checkCommand':'work/venv/Scripts/python.exe -B -X utf8 work/morning-2026-12-04/independent-review/desolace_routes-review-candidate-checks.py','frozenAuthorIntegrity':{'result':'PASS','files':78,'manifestSHA256':sha(P/'frozen-artifact-hashes.json'),'allFileHashesBefore':frozenBefore,'allFileHashesAfter':frozenAfter,'mutatedAuthorFiles':[]},'issues':[],'unresolvedRequiredFindings':0,'nativeMyanmarProofreading':'pending','newPronunciationApproval':'pending','currentLiveForeverVerification':'not tested','controllerHardwareVerification':'not tested','mutatedCandidateProductStateGit':False}
out=O/'desolace_routes-correction-review.json';save(out,result);print(json.dumps({'result':'PASS','reviewType':'No-changes candidate verification','reportSHA256':sha(out),'candidateFiles':len(after),'quests':18,'slots':90,'enabledFields':87,'semanticPositiveContracts':52,'negativeControls':17,'frozenAuthorFiles':78}))