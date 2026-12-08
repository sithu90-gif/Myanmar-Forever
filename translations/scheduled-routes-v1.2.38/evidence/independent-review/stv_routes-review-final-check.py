from pathlib import Path
import json,hashlib,re,copy,sys,datetime
ROOT=Path.cwd();W=ROOT/'work/morning-2026-12-09';P=W/'stv_routes';C=W/'root-reviewed/stv_routes';O=W/'independent-review';R=ROOT/'work/Myanmar-Forever-v1.2.38';DOC=W/'reviewed-evidence/stv_routes/source-boundaries.json'
rd=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ts=lambda t:hashlib.sha256(t.encode('utf8')).hexdigest() if t is not None else None
def wr(n,v):
 assert n=='stv_routes-correction-review.json'or n.startswith('stv_routes-review-')
 (O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
def guard_frozen():
 mf=P/'frozen-artifact-hashes.json';assert sha(mf)=='39a9ab8c06f51e387c4472d260eb8f25bfb32ed54de44b02602e962cfc819c30';f=rd(mf)['sha256'];assert len(f)==71
 for n,h in f.items():assert sha(P/n)==h,(n,'author frozen changed')
 im=O/'stv_routes-review-manifest.json';assert sha(im)=='b17321d8767273c9ae5bb36bc56f2c8e816e67a4d687f0e73703e47d0784e3b6'
 for n,h in rd(im)['sha256'].items():assert sha(O/n)==h,(n,'initial review changed')
 return {'authorFiles':71,'authorManifestSHA256':sha(mf),'initialReportSHA256':sha(O/'stv_routes.json'),'initialReviewManifestSHA256':sha(im),'allHashesMatch':True}
before=guard_frozen();initial=rd(O/'stv_routes.json');assert before['initialReportSHA256']=='ad087718925338ede0ca469fe0871be620b7cd792fcb83c896ececcfa7cd8bfb'
names={'edited.json','pronunciations.json','review-audit.json','annotation-exceptions.json','accepted-corrections.json'};assert {p.name for p in C.iterdir()if p.is_file()}==names
candidateBefore={n:sha(C/n)for n in sorted(names)};docBefore=sha(DOC);approved=rd(W/'approved-corrections.json');assert approved['independentReportSHA256']['stv_routes']==before['initialReportSHA256'] and not approved['acceptedFields']['stv_routes']
fix=next(x for x in approved['acceptedEvidenceCorrections']if x['partition']=='stv_routes');assert fix['file']=='source-boundaries.json'and fix['correctionCount']==39
assert fix['authorFileSHA256']==sha(P/'source-boundaries.json')and fix['correctedFileSHA256']==docBefore
originalDoc=rd(P/'source-boundaries.json');reviewedDoc=rd(DOC);expected=copy.deepcopy(originalDoc);assert len(initial['evidenceIssues'])==39
sys.path.insert(0,str(R/'tools'));import build_release as b
from fetch_quest_sources import parse_wowhead,clean
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'));from linguistic_lint import lint
english=rd(P/'english-sources.json');author=rd(P/'edited.json');candidate=rd(C/'edited.json');audit={str(r['id']):r for r in rd(C/'review-audit.json')};pron=rd(C/'pronunciations.json');exceptions=rd(C/'annotation-exceptions.json');holds=rd(P/'held-fields.json');prov=rd(P/'comparison-provenance.json');selection=rd(W/'selection.json');ids=[str(q)for g in selection['reviewGroups']['stv_routes']for q in g]
assert len(ids)==23 and set(candidate)==set(author)==set(english)==set(audit)==set(ids)
# No text or annotation changes were requested; preserve all115 previously fully read values.
assert candidate==author
for n in ['edited.json','pronunciations.json','review-audit.json','annotation-exceptions.json']:assert sha(C/n)==sha(P/n)
assert rd(C/'accepted-corrections.json')=={'result':'Candidate copied or guarded corrections applied; review disposition recorded separately','changes':[],'originalAuthorImmutable':True}
headingChecks=[]
for issue in initial['evidenceIssues']:
 assert issue['file']=='source-boundaries.json'and issue['authorFileSHA256']==sha(P/'source-boundaries.json')
 q,k,f=issue['jsonPath'];assert k=='headingStates'and issue['oldValue']is False and issue['newValue']is True
 assert expected[q][k][f]is False and reviewedDoc[q][k][f]is True
 html=(P/(q+'-wowhead.html')).read_text(encoding='utf8');assert sha(P/(q+'-wowhead.html'))==issue['sourceEvidence']['sourceHTMLSHA256']
 label='Progress'if f=='progress'else'Completion';found=[m[0]for m in re.finditer(r'<h2\b[^>]*>(.*?)</h2>',html,re.S)if clean(m[1])==label]
 assert len(found)==1 and '<a 'in found[0]and 'heading-size-3'in found[0]and found[0]==issue['sourceEvidence']['headingHTML']
 state='progress'if f=='progress'else'completion';reply=re.search(r'<div id="lknlksndgg-'+state+r'"[^>]*>(.*?)</div>',html,re.S);assert reply and clean(reply[1])==english[q]['english'][f]
 assert ts(english[q]['english'][f])==issue['sourceEvidence']['englishSHA256']
 expected[q][k][f]=True
 headingChecks.append({'id':int(q),'field':f,'jsonPath':issue['jsonPath'],'oldValue':False,'reviewedValue':True,'headingHTML':found[0],'hiddenReplyMatchesCanonicalEnglish':True,'sourceHTMLSHA256':sha(P/(q+'-wowhead.html')),'englishSHA256':ts(english[q]['english'][f]),'result':'PASS'})
assert expected==reviewedDoc,'Unexpected documentary change outside accepted39leaves'
absent=[]
for q,row in reviewedDoc.items():
 h=(P/(q+'-wowhead.html')).read_text(encoding='utf8')
 assert parse_wowhead(h)==english[q]['english']
 for f,label in [('detail','Description'),('progress','Progress'),('complete','Completion')]:
  found=any(clean(m[1])==label for m in re.finditer(r'<h2\b[^>]*>(.*?)</h2>',h,re.S));assert row['headingStates'][f]==found==(english[q]['english'][f]is not None)
  if not found:assert originalDoc[q]['headingStates'][f]is False;absent.append({'id':int(q),'field':f})
assert len(absent)==7
# Actual final candidate lint and validate_fields, then all current hash aliases and raw chains.
assert not lint(candidate,pron,exceptions)
fieldChecks=[];seen=set();aliasCount=0
holdset={(str(h['id']),h['field'])for h in holds}
for q in ids:
 b.validate_fields(q,candidate[q],english[q],audit[q],holdset)
 for f in ['title','detail','objective','progress','complete']:
  en=english[q]['english'][f];my=candidate[q][f];assert my==author[q][f]
  ev=audit[q]['fields'][f];assert ev['englishSHA256']==ts(en)
  for k,v in ev.items():
   if k.casefold()in {'myanmarsha256','editedsha256','finaleditedsha256','readfinaleditedsha256','readmyanmarsha256'}:assert v==ts(my);aliasCount+=1
  p=prov['fields'][q][f];assert p['englishSHA256']==ts(en)and p['editedSHA256']==ts(my)
  if en is not None:
   rq=rd(P/p['rawDeepLRequestFile']);rp=rd(P/p['rawDeepLResponseFile']);ix=rd(P/p['rawDeepLIndexFile']);i=p['requestIndex'];out=rp['structuredContent']['translations'][p['responseTargetIndex']]['translations'][p['responseIndex']]['text']
   assert rq['text'][i]==en and ix[i]['text']==en and ix[i]['englishSHA256']==ts(en)and str(ix[i]['id'])==q and ix[i]['field']==f
   assert ts(out)==p['rawDeepLSHA256']and not rp['isError'];pair=(p['rawDeepLRequestFile'],i);assert pair not in seen;seen.add(pair)
  else:assert my is None and p['rawDeepLSHA256']is None
  fieldChecks.append({'id':int(q),'field':f,'englishSHA256':ts(en),'reviewedMyanmarSHA256':ts(my),'unchangedFromInitialFullReview':True,'canonicalAuditAliasesMatch':True})
assert len(fieldChecks)==115 and len(seen)==107 and sum(bool(v)for fs in candidate.values()for v in fs.values())==106
for batch in prov['batchFiles']:
 for key,hk in [('requestFile','requestSHA256'),('responseFile','responseSHA256'),('indexFile','indexSHA256')]:assert sha(P/batch[key])==batch[hk]
assert sum(len(rd(P/r['requestFile'])['text'])for r in prov['batchFiles'])==107
# Explicitly retain the full617 unit hold and its genuine original proposal.
assert len(holds)==1 and holdset=={('617','objective')}and candidate['617']['objective']is None
hold=holds[0];assert hold['sourceEnglish']==english['617']['english']['objective']and'10 Bundles'in hold['sourceEnglish']
assert'ten stalks'in english['617']['english']['detail']and'10 stalks'in english['617']['english']['complete']
assert hold['relatedPrimaryClaims']['installedTargetItemID']==4029 and hold['relatedPrimaryClaims']['distinct623ProvidedBundleItemID']==4028
rq=rd(P/hold['rawDeepLRequestFile']);rp=rd(P/hold['rawDeepLResponseFile']);out=rp['structuredContent']['translations'][hold['responseTargetIndex']]['translations'][hold['responseIndex']]['text'];assert rq['text'][hold['requestIndex']]==hold['sourceEnglish']and out==hold['rawDeepLProposal']and ts(out)==hold['rawDeepLSHA256']
for key in ['Request','Response','Index']:assert sha(P/hold['rawDeepL'+key+'File'])==hold['rawDeepL'+key+'SHA256']
assert all(candidate['1127'][f]is None and english['1127']['english'][f]is None for f in ['progress','complete'])
assert all(candidate['593'][f]is None and english['593']['english'][f]is None for f in ['detail','objective'])
assert 'Wharfmaster Lozgil (ဝေါ့ဖ်မားစတာ လော့ဇ်ဂီလ်)'in candidate['97332']['complete']
core=rd(W/'maintained-pronunciations.json');assert len(core)==6468 and all(pron.get(k)==v for k,v in core.items())
# Earlier111 meaningful bad controls used byte-identical text/pronunciation/exception inputs.
controls=rd(O/'stv_routes-review-contracts.json');assert len(controls['negativeCases'])==111 and all(r['result']=='rejected'for r in controls['negativeCases'])
for q,fs in controls['guardedFinalFields'].items():
 for f,h in fs.items():assert h==ts(candidate[q][f])
after=guard_frozen();candidateAfter={n:sha(C/n)for n in sorted(names)};assert candidateAfter==candidateBefore and sha(DOC)==docBefore
check={'file':'source-boundaries.json','originalSHA256':sha(P/'source-boundaries.json'),'reviewedCopySHA256':sha(DOC),'result':'PASS: all39acceptedheading leaves match actual hidden source headings/replies; allother documentary leaves unchanged.','checks':{'acceptedLeafCorrections':39,'actualHiddenProgressHeadings':17,'actualHiddenCompletionHeadings':22,'all69HeadingPresenceValuesMatchSourceFields':True,'allOtherDocumentaryLeavesUnchanged':True,'actualAbsentHeadingStatesUnchanged':absent,'originalAuthorBytesUnchanged':True},'affectedLeaves':headingChecks}
report={'result':'PASS','partition':'stv_routes','questIDs':23,'fieldSlots':115,'sourcedFields':107,'enabledFields':106,'initialReviewSHA256':before['initialReportSHA256'],'candidateHashesAfter':candidateAfter,'affectedFields':[],'affectedEvidenceChecks':[check],'checks':{'candidateLinguisticLint':'PASS: actual lint ran on final candidate text/pronunciations/exceptions.','candidateValidateFields':'PASS: actual build_release.validate_fields ran for all23quests/115slots.','candidateMyanmarEquality':'PASS: all115values equal the author values fully reread in the initial independent review. This follow-up is an equality and affected-document check, not a claim of another complete bilingual reread.','canonicalCurrentHashAliases':{'result':'PASS','fieldSlots':115,'currentMyanmarHashAliases':aliasCount,'rawSourceChainsAccountedOnce':107},'formal617ObjectiveHold':'PASS: full objective stays null; genuine proposal and its rawrequest/response/index/source hashes preserved;10Bundles versus ten/10stalks and item4029x10 remain unresolved, distinct from623provided4028.','1127SparseStates':'PASS: currentProgress/Completion stay null; no upstream-only states invented.','593SparseStates':'PASS: detail/objective stay null; directheadingProgress unchanged.','fullLozgilIdentity':'PASS: wholeWharfmasterLozgil plus maintained full pronunciation unchanged in97332.complete; initial actualTOC/prior97328proof remains pinned.','initial111BadControls':'PASS: identicalcandidate115field hashes match all previously tested control inputs;111original meaningful controls remain rejected.','candidateFilesUnchangedDuringReview':True,'initialReviewUnchanged':True,'frozenAuthorFilesUnchanged':71},'fieldChecks':fieldChecks,'frozenIntegrity':{'before':before,'after':after},'formalHold':{'id':617,'field':'objective','englishSHA256':hold['englishSHA256'],'rawProposalSHA256':hold['rawDeepLSHA256'],'candidateMyanmarSHA256':None},'pending':{'nativeMyanmarProofreading':'pending','newPronunciationApproval':'55newproposals pending native review','currentLiveForeverVerification':'not tested','controllerHardwareVerification':'not tested'},'checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat()}
wr('stv_routes-correction-review.json',report)
receipt={'result':'PASS','candidateHashesAfter':candidateAfter,'correctedEvidenceSHA256':sha(DOC),'initialReviewSHA256':before['initialReportSHA256'],'fieldSlotsUnchanged':115,'actualCandidateLinguisticLint':'PASS','actualCandidateValidateFields':'PASS','rawSourceProofChains':107,'headingLeafCorrectionsVerified':39,'remainingDocLeavesUnchanged':True,'frozenAuthorFilesBeforeAfter':71,'finalReviewSHA256':sha(O/'stv_routes-correction-review.json')}
wr('stv_routes-review-final-check.json',receipt)
owned=[O/'stv_routes-review-final-check.py',O/'stv_routes-review-final-check.json',O/'stv_routes-correction-review.json']
for p in owned:
 assert b'\r'not in p.read_bytes()and not any(line.rstrip()!=line for line in p.read_text(encoding='utf8').splitlines())
wr('stv_routes-review-final-manifest.json',{'result':'PASS','sha256':{p.name:sha(p)for p in owned},'excluded':['stv_routes-review-final-manifest.json(self)'],'initialReviewManifestUnchangedSHA256':before['initialReviewManifestSHA256']})
for n,h in rd(O/'stv_routes-review-final-manifest.json')['sha256'].items():assert sha(O/n)==h
print(json.dumps(receipt,ensure_ascii=False))
