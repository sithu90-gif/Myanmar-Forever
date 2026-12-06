from pathlib import Path
import json,sys,hashlib,datetime
ROOT=Path.cwd();W=ROOT/'work/morning-2026-12-07';P=W/'desolace_routes';O=W/'independent-review';C=W/'root-reviewed/desolace_routes';R=ROOT/'work/Myanmar-Forever-v1.2.34'
rd=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
hs=lambda t:hashlib.sha256(t.encode('utf8')).hexdigest() if t is not None else None
write=lambda p,v:p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
manifest=rd(P/'frozen-artifact-hashes.json');frozenBefore={n:sha(P/n) for n in manifest['sha256']};assert frozenBefore==manifest['sha256'] and len(frozenBefore)==56
originalReport=O/'desolace_routes.json';assert sha(originalReport)=='beaa608c4a6681fccedc5932b8e25a1d8bd06d8db705050fbd806b39b6f09fd2'
approved=rd(W/'approved-corrections.json');assert approved['independentReportSHA256']['desolace_routes']==sha(originalReport) and approved['acceptedFields']['desolace_routes']==[]
originalReviewerPaths=[p for p in O.rglob('*') if p.is_file() and (p.name=='desolace_routes.json' or p.relative_to(O).as_posix().startswith('desolace_routes-review-')) and not p.name.startswith('desolace_routes-review-final')]
reviewerBefore={p.relative_to(O).as_posix():sha(p) for p in originalReviewerPaths}
names=['edited.json','pronunciations.json','review-audit.json','annotation-exceptions.json','accepted-corrections.json'];assert {p.name for p in C.iterdir()}==set(names)
candidateBefore={n:sha(C/n) for n in names}
for n in names[:4]:assert (C/n).read_bytes()==(P/n).read_bytes(),n
accepted=rd(C/'accepted-corrections.json');assert accepted['changes']==[] and accepted['originalAuthorImmutable'] is True
assert 'Candidate copied' in accepted['result']
# Same original root-validator code: redirect only its terminal report write.
validator=W/'verify_workers.py';code=validator.read_text(encoding='utf8');old='(W/filename if len(groups)==3 else W/groups[0]/filename).write_text';new="(W/'independent-review/desolace_routes-review-final-raw.json').write_text";assert code.count(old)==1
sys.argv=[str(validator),'desolace_routes'];exec(compile(code.replace(old,new),str(validator),'exec'),{'__file__':str(validator),'__name__':'__main__'})
sys.path.insert(0,str(R/'tools'));import build_release as b
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'));from linguistic_lint import lint
edited=rd(C/'edited.json');pron=rd(C/'pronunciations.json');audit={str(x['id']):x for x in rd(C/'review-audit.json')};english=rd(P/'english-sources.json');prov=rd(P/'comparison-provenance.json');holds=rd(P/'held-fields.json');assert holds==[]
assert not lint(edited,pron,rd(C/'annotation-exceptions.json'))
nulls=[];guarded={};aliasCount=0
for q,fs in edited.items():
 b.validate_fields(q,fs,english[q],audit[q],set());guarded[q]={}
 for f,t in fs.items():
  en=english[q]['english'][f];a=audit[q]['fields'][f];p=prov['fields'][q][f]
  assert a['englishSHA256']==p['englishSHA256']==hs(en);aliasCount+=2
  for k in ['myanmarSHA256','editedSHA256','finalEditedSHA256']:assert a[k]==hs(t);aliasCount+=1
  assert p['editedSHA256']==hs(t);aliasCount+=1
  assert a['rawDeepLSHA256']==p['rawDeepLSHA256']
  if en is None:
   assert t is None and a['sourceState']=='unavailable' and p['rawDeepLSHA256'] is None;nulls.append({'id':int(q),'field':f})
  else:assert t is not None and a['sourceState']=='available'
  guarded[q][f]={'englishSHA256':hs(en),'reviewedMyanmarSHA256':hs(t),'state':'enabled' if t is not None else 'unavailable'}
assert len(edited)==13 and sum(len(fs) for fs in edited.values())==65 and len(nulls)==5 and sum(t is not None for fs in edited.values() for t in fs.values())==60
candidateAfter={n:sha(C/n) for n in names};assert candidateBefore==candidateAfter
frozenAfter={n:sha(P/n) for n in frozenBefore};assert frozenAfter==frozenBefore
reviewerAfter={p.relative_to(O).as_posix():sha(p) for p in originalReviewerPaths};assert reviewerBefore==reviewerAfter
for p in [Path(__file__)]:assert b'\r' not in p.read_bytes() and all(line==line.rstrip() for line in p.read_text(encoding='utf8').splitlines())
report={'result':'PASS','partition':'desolace_routes','version':'1.2.34','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'questIDs':13,'fieldSlots':65,'enabledFields':60,'unavailableFields':5,'formalHolds':0,'candidateHashesBefore':candidateBefore,'candidateHashesAfter':candidateAfter,'contentFilesByteIdenticalToFrozenAuthor':names[:4],'acceptedCorrections':{'operations':0,'changes':[],'originalAuthorImmutable':True,'disposition':'Truthful zero-operation copied candidate; no field, pronunciation, exception or review-audit changes.'},'checks':{'actualScopedRootValidator':'PASS','rawReceipt':'desolace_routes-review-final-raw.json','rootValidatorSHA256':sha(validator),'validatorChange':'Only terminal WRITE destination redirected; every validation expression/branch preserved.','candidateLinguisticLint':'PASS','candidateValidateFields':'PASS all 65 slots','canonicalHashAliases':'PASS '+str(aliasCount)+' English/current-Myanmar aliases','nullAndHoldGuards':'PASS 5 source-declared unavailable progress slots remain null; no formal holds or new fills','rereadDisposition':'All four content files byte-identical to the frozen author already actually reread independently in groups 7+6; no changed field needed another reread.','helperWhitespace':'UTF8 LF with no trailing whitespace'},'quests':[{'id':int(q),'fieldsReviewed':list(fs),'issues':[],'fields':guarded[q]} for q,fs in edited.items()],'issues':[],'evidenceIssues':[],'unavailableStates':nulls,'authorFrozenIntegrity':{'result':'PASS','files':56,'manifestSHA256':sha(P/'frozen-artifact-hashes.json'),'before':frozenBefore,'after':frozenAfter},'originalIndependentReviewIntegrity':{'result':'PASS','reportSHA256':sha(originalReport),'originalFiles':len(reviewerBefore),'before':reviewerBefore,'after':reviewerAfter},'sourceFormatting':'Frozen raw fetched.json remains byte-identical with original CRLF; no normalization.','nativeMyanmarProofreading':'pending','newPronunciationNativeReview':'pending','currentLiveVerification':'not tested','controllerVerification':'not tested','simulationIsLiveVerification':False}
write(O/'desolace_routes-correction-review.json',report)
assert rd(O/'desolace_routes-correction-review.json')['candidateHashesAfter']==candidateAfter
assert {n:sha(P/n) for n in frozenBefore}==frozenBefore and {p.relative_to(O).as_posix():sha(p) for p in originalReviewerPaths}==reviewerBefore
print(json.dumps({'result':'PASS','reportSHA256':sha(O/'desolace_routes-correction-review.json'),'candidateHashesAfter':candidateAfter,'frozenFilesUnchanged':56,'originalIndependentReviewFilesUnchanged':len(reviewerBefore),'slots':65,'nulls':5},ensure_ascii=False))
