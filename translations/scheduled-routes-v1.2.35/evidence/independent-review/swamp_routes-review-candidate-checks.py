from pathlib import Path
import json,hashlib,sys,re,datetime,copy
P=Path.cwd();W=P/'work/afternoon-2026-12-07';F=W/'swamp_routes';C=W/'root-reviewed/swamp_routes';O=W/'independent-review';R=P/'work/Myanmar-Forever-v1.2.35'
rd=lambda p:json.loads(p.read_text(encoding='utf8'))
sh=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
th=lambda s:hashlib.sha256(s.encode('utf8')).hexdigest() if s is not None else None
wr=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
files=['edited.json','pronunciations.json','review-audit.json','annotation-exceptions.json','accepted-corrections.json'];assert {p.name for p in C.iterdir()}==set(files)
candidateBefore={n:sh(C/n) for n in files};manifestSHA='b776f1835932d9e2c2c308969e81f30ddfb50dcf7b58439119d8e32a9a9b7e58';reportSHA='3b3608be8eb34bf4b451e414bf8c7cfdd68a282dbd6025c50eb1a153e19c5a1f'
def checkOriginals():
 assert sh(O/'swamp_routes.json')==reportSHA
 assert sh(F/'frozen-artifact-hashes.json')==manifestSHA
 frozen=rd(F/'frozen-artifact-hashes.json')['sha256'];assert len(frozen)==74
 assert {p.name for p in F.iterdir()}==set(frozen)|{'frozen-artifact-hashes.json'}
 assert all(sh(F/n)==v for n,v in frozen.items())
 return {'manifestSHA256':manifestSHA,'independentOriginalReportSHA256':reportSHA,'ownedArtifacts':74,'allSHA256':frozen,'result':'PASS'}
before=checkOriginals();report=rd(O/'swamp_routes.json');approved=rd(W/'approved-corrections.json');assert approved['independentReportSHA256']['swamp_routes']==reportSHA;assert approved['acceptedFields']['swamp_routes']==['1426.complete']
author=rd(F/'edited.json');candidate=rd(C/'edited.json');source=rd(F/'english-sources.json');aAudit=rd(F/'review-audit.json');cAudit=rd(C/'review-audit.json');byID={str(x['id']):x for x in cAudit};authorByID={str(x['id']):x for x in aAudit};changed=[];unchangedEnabled=0;unchangedNull=0
assert set(author)==set(candidate)==set(source)==set(byID)
for q,row in author.items():
 assert set(row)==set(candidate[q])==set(source[q]['english'])
 for f,t in row.items():
  if candidate[q][f]!=t:changed.append(q+'.'+f)
  elif t is None:unchangedNull+=1
  else:unchangedEnabled+=1
assert changed==['1426.complete'] and unchangedEnabled==113 and unchangedNull==6
q='1426';f='complete';issue=next(x for x in report['quests'] if x['id']==1426)['issues'][0];old=author[q][f];new=candidate[q][f];en=source[q]['english'][f]
assert th(en)==issue['englishSHA256']=='a53e4a669379e5b834ed15e4945ded94684a659faee81e44707e71c05acfb31d';assert old==issue['old'];assert th(old)==issue['reviewedMyanmarSHA256']=='a783bb319a71672fd3f96235689304b01f76b3f7331539246443ea28af92b9c0';assert new==issue['new']==issue['proposedFullField'];assert th(new)=='2f81ff93327cc7b3f80807481165f0223521b781cea7f99c7558c0cd64acd7f3';assert new==old.replace(issue['changedSentenceBefore'],issue['changedSentenceAfter']);assert new.count('\n\n')==en.count('\n\n')==2
assert old.split('\n\n')[1:]==new.split('\n\n')[1:]
assert sh(C/'pronunciations.json')==sh(F/'pronunciations.json') and sh(C/'annotation-exceptions.json')==sh(F/'annotation-exceptions.json')
accepted=rd(C/'accepted-corrections.json');assert accepted['originalAuthorImmutable'] is True and len(accepted['changes'])==1;change=accepted['changes'][0];assert change=={'id':1426,'field':'complete','englishSHA256':th(en),'priorMyanmarSHA256':th(old),'correctedMyanmarSHA256':th(new),'reason':issue['reason']}
sys.path.insert(0,str(R/'tools'));import build_release as b
from fetch_quest_sources import parse_wowhead
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'));from linguistic_lint import lint
assert not lint(candidate,rd(C/'pronunciations.json'),rd(C/'annotation-exceptions.json'))
fieldCount=0;aliases=0
for q,fs in candidate.items():
 b.validate_fields(q,fs,source[q],byID[q],set())
 for f,text in fs.items():
  ev=byID[q]['fields'][f];original=authorByID[q]['fields'][f]
  assert ev['englishSHA256']==th(source[q]['english'][f]) and ev['sourceHTMLSHA256']==source[q]['sourceHTMLSHA256']
  for key in ['myanmarSHA256','editedSHA256','finalEditedSHA256']:assert ev[key]==th(text);aliases+=1
  assert ev['rawDeepLSHA256']==original['rawDeepLSHA256'];assert ev['authorOriginalRawDeepLSHA256']==original['authorOriginalRawDeepLSHA256']
  if q+'.'+f!='1426.complete':assert ev==original
  else:
   expected=copy.deepcopy(original);expected.update(myanmarSHA256=th(new),editedSHA256=th(new),finalEditedSHA256=th(new),authorEditedSHA256=th(old),authorFinalEditedSHA256=th(old));assert ev==expected
  english=source[q]['english'][f]
  if english:
   fieldCount+=1;assert english.count('\n\n')==text.count('\n\n')
   for marker in ['<name>','<class>','<race>']:assert english.count(marker)==text.count(marker)
assert fieldCount==114 and aliases==360
assert parse_wowhead((F/'1426-wowhead.html').read_text(encoding='utf8'))['complete']==en
# Existing source-bound validator, using the candidate as its data input; all logic is unchanged.
p=F/'check-owned-contracts.py';s=p.read_text(encoding='utf8');oldLoad="d=read(D/'edited.json')";newLoad="d=read(D.parent/'root-reviewed/swamp_routes/edited.json')";oldWrite="(D/'semantic-check-receipt.json')";newWrite="(D.parent/'independent-review/swamp_routes-review-candidate-semantic.json')";assert s.count(oldLoad)==s.count(oldWrite)==1
exec(compile(s.replace(oldLoad,newLoad).replace(oldWrite,newWrite),str(p),'exec'),{'__file__':str(p),'__name__':'__main__'})
existing=rd(O/'swamp_routes-review-candidate-semantic.json');assert existing['result']=='PASS' and len(existing['negativeCases'])==80
contract=report['supplementalSourceBoundSemanticProposals'][0];assert contract in approved['additionalSemanticContracts'];assert contract['englishTerms']==['fish men','know pain'];assert all(t.casefold() in en.casefold() for t in contract['englishTerms']);assert contract['englishSHA256']==th(en) and contract['proposedMyanmarSHA256']==th(new)
def actorCheck(t):assert all(x in t for x in contract['terms']) and not any(x in t for x in contract['forbidden'])
actorCheck(new);actorBad=[];sentence=contract['terms'][0]
for label,broken in [('Original speaker-knowledge sentence',old),('Removed fish-men experience',new.replace(sentence,'')),('Speaker substituted for fish-men',new.replace(sentence,'ငါ နာကျင်မှုအရသာကို သိသွားပြီ။'))]:
 try:actorCheck(broken)
 except AssertionError:actorBad.append({'case':label,'result':'rejected'})
 else:raise AssertionError(label)
after=checkOriginals();assert before==after;candidateAfter={n:sh(C/n) for n in files};assert candidateBefore==candidateAfter
checks={'result':'PASS','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'partition':'swamp_routes','candidateHashesBefore':candidateBefore,'candidateHashesAfter':candidateAfter,'frozenBefore':before,'frozenAfter':after,'approvedCorrectionsSHA256':sh(W/'approved-corrections.json'),'changedFields':changed,'unchangedEnabledFieldsVerifiedEqual':113,'unchangedUnavailableFieldsVerifiedEqual':6,'sourceFieldHash':th(en),'oldFieldHash':th(old),'correctedFieldHash':th(new),'actualLinguisticLint':'PASS','actualValidateFields':'PASS all24records/120slots','canonicalCurrentAuditHashAliases':aliases,'all114ParagraphMarkerChecks':'PASS','originalRawDeepLHashesRetained':'PASS','candidateAuditChangeScope':'Only1426.complete current three final hash aliases updated; two explicitly historical author aliases added; allother119auditfields exactequal','existingSourceSemanticControls':{'result':'PASS','identityContracts':24,'numericBindings':16,'writtenContracts':3,'actionContracts':20,'orderedContracts':6,'directionBindings':10,'meaningfulNegativeControls':80,'receiptSHA256':sh(O/'swamp_routes-review-candidate-semantic.json')},'additionalActorSourceContract':contract,'additionalActorNegativeControls':actorBad,'candidateAndAuthorMutatedByReviewer':False}
wr(O/'swamp_routes-review-candidate-integrity.json',checks)
final={'result':'PASS','partition':'swamp_routes','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reviewKind':'Independent affected-field correction review after root guarded derivation','originalReviewSHA256':reportSHA,'candidateHashesBefore':candidateBefore,'candidateHashesAfter':candidateAfter,'affectedFields':[{'id':1426,'field':'complete','englishSHA256':th(en),'reviewedAuthorMyanmarSHA256':th(old),'reviewedCorrectedMyanmarSHA256':th(new),'sourceHTMLSHA256':source['1426']['sourceHTMLSHA256'],'fullEnglishOldAndCorrectedMyanmarActuallyReread':True,'paragraphsActuallyReread':3,'review':'The revised sentence explicitly makes the fish-men experience and know pain. In the full three-paragraph completion it preserves Katar’s cruel satisfaction in the player’s devastation, their need to refortify, his pleasure when their screams cease, and the optional invitation for further killing with another reward. Only the approved sentence changed; the rest of the field is exact equal.','issues':[]}],'unchangedEnabledFields':{'count':113,'verification':'Exact equality with the frozen author text whose complete independent English/Myanmar reread is recorded in swamp_routes.json; no second full linguistic reread is claimed for these113 fields.'},'unchangedUnavailableSlots':6,'acceptedCorrectionCount':1,'checks':checks,'nativeMyanmarProofreading':'pending, not inferred from assisted review','newPronunciationApproval':'pending native review','currentLiveForeverVerification':'not tested','controllerHardwareVerification':'not tested','receiptSHA256':sh(O/'swamp_routes-review-candidate-integrity.json')}
wr(O/'swamp_routes-correction-review.json',final)
assert candidateAfter=={n:sh(C/n) for n in files};checkOriginals()
print(json.dumps({'result':'PASS','changedFields':changed,'unchangedEnabledFields':113,'unchangedUnavailableSlots':6,'existingBadControls':80,'actorBadControls':len(actorBad),'candidateHashesAfter':candidateAfter,'correctionReviewSHA256':sh(O/'swamp_routes-correction-review.json')},ensure_ascii=False))
