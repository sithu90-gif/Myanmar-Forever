from pathlib import Path
import json,hashlib,copy,re,sys,datetime
ROOT=Path.cwd();W=ROOT/'work/afternoon-2026-12-08';P=W/'stv_routes';C=W/'root-reviewed/stv_routes';D=W/'reviewed-evidence/stv_routes';O=W/'independent-review';R=ROOT/'work/Myanmar-Forever-v1.2.37'
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();th=lambda t:hashlib.sha256(t.encode()).hexdigest() if t is not None else None
save=lambda n,d:(O/n).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
initialPath=O/'stv_routes.json';assert sha(initialPath)=='5f7c0cdad083320f6cefe7d771ecfb755a1772f10ab431aaf64478275d648270';initial=read(initialPath);manifest=read(W/'frozen-author-manifests.json')['partitions']['stv_routes'];frozenBefore={n:sha(P/n) for n in manifest['sha256']};assert frozenBefore==manifest['sha256'];assert sha(P/'frozen-artifact-hashes.json')==manifest['manifestSHA256']
names=['edited.json','pronunciations.json','review-audit.json','annotation-exceptions.json','accepted-corrections.json'];before={n:sha(C/n) for n in names};E=read(P/'english-sources.json');M=read(P/'edited.json');new=read(C/'edited.json');audit={str(x['id']):x for x in read(C/'review-audit.json')};accepted=read(C/'accepted-corrections.json');approved=read(W/'approved-corrections.json');holds=[x for x in approved['additionalHolds'] if x['partition']=='stv_routes'];expected=copy.deepcopy(M);touched=[]
for q in initial['quests']:
 for issue in q['issues']:
  i=str(q['id']);f=issue['field'];assert issue['englishSHA256']==th(E[i]['english'][f]);assert issue['reviewedMyanmarSHA256']==th(M[i][f]);assert issue['old']==M[i][f];assert new[i][f]==issue['new']==issue['proposedFullField'];expected[i][f]=issue['new'];touched.append((i,f))
assert len(holds)==1;hold=holds[0];assert hold['id']==97420 and hold['field']=='objective';assert hold['englishSHA256']==th(E['97420']['english']['objective']);assert hold['reviewedMyanmarSHA256']==hold['proposalSHA256']==th(M['97420']['objective']);assert hold['proposedMyanmar']==M['97420']['objective'];expected['97420']['objective']=None;touched.append(('97420','objective'));assert new==expected
unchanged=sum(new[q][f]==M[q][f] for q in M for f in M[q]);assert unchanged==116
for f in ['title','detail','progress','complete']:assert new['97420'][f]==M['97420'][f]
sys.path.insert(0,str(R/'tools'));import build_release as b
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'));from linguistic_lint import lint
from fetch_quest_sources import parse_wowhead
pn=read(C/'pronunciations.json');originalPn=read(P/'pronunciations.json');extra={k:v for k,v in pn.items() if k not in originalPn};assert extra==initial['pronunciationOverrides'];assert all(pn[k]==v for k,v in originalPn.items())
assert pn['Stranglethorn Tigress']==pn['Stranglethorn']+' '+pn['Pristine Tigress Fang'].split(' ')[1]
assert pn['Venture Co. Geologist'].startswith(pn['Venture Co.']+' ')
ex=read(C/'annotation-exceptions.json');expectedEx=copy.deepcopy(read(P/'annotation-exceptions.json'))
for q,fs in initial['annotationExceptionAdditions'].items():
 for f,ts in fs.items():expectedEx.setdefault(q,{}).setdefault(f,{}).update(ts)
assert ex==expectedEx;assert len(initial['annotationExceptionAdditions']['213']['detail'])==1 and 'Geologist' in initial['annotationExceptionAdditions']['213']['detail'];assert not lint(new,pn,ex)
canonicalAliases=0
for q,fs in new.items():
 assert parse_wowhead((P/(q+'-wowhead.html')).read_text(encoding='utf8'))==E[q]['english']
 b.validate_fields(q,fs,E[q],audit[q],{(str(h['id']),h['field']) for h in holds})
 for f,t in fs.items():
  assert audit[q]['fields'][f]['englishSHA256']==th(E[q]['english'][f])
  for k,v in audit[q]['fields'][f].items():
   if k.casefold() in {'editedsha256','finaleditedsha256','myanmarsha256','readfinaleditedsha256','readmyanmarsha256'}:assert v==th(t),(q,f,k);canonicalAliases+=1
for q,f in touched[:3]:
 en=E[q]['english'][f];my=new[q][f];assert en.count('\n\n')==my.count('\n\n');assert re.findall(r'<(?:name|class|race)>',en)==re.findall(r'<(?:name|class|race)>',my);assert (en.startswith('<'),en.endswith('>'))==(my.startswith('<'),my.endswith('>'))
# Every original-to-derived documentary difference is exactly one approved leaf mutation.
affected=[]
byfile={}
for issue in initial['evidenceIssues']:byfile.setdefault(issue['file'],[]).append(issue)
assert len(byfile)==6 and sum(len(v) for v in byfile.values())==16
for file,corrections in byfile.items():
 original=read(P/file);wanted=copy.deepcopy(original);actual=read(D/file)
 for item in corrections:
  assert sha(P/file)==item['authorFileSHA256'];parent=wanted
  for k in item['jsonPath'][:-1]:parent=parent[k]
  k=item['jsonPath'][-1];assert parent[k]==item['oldValue'];parent[k]=item['newValue']
 assert actual==wanted,(file,'Unexpected documentary mutation')
 affected.append({'file':file,'originalSHA256':sha(P/file),'reviewedCopySHA256':sha(D/file),'result':'PASS exact guarded corrections; every other value unchanged','actualChecks':{'guardedApprovedLeaves':len(corrections),'originalFileHashAndOldValues':'PASS','approvedNewValues':'PASS','entireExpectedCopyEquality':'PASS','unrelatedLeavesUnchanged':'PASS','sourceMeaningRead':'PASS; exact NPC684/1713 panthers and772 tigress, compensation/commendation well uses, or unaffected97420detail identities as applicable'}})
# Exact source-backed identities from raw primary mappers; no neighboring-record inference.
DJSON=json.JSONDecoder();mapper={}
for q in ['213','570','97329','97331','97420']:
 html=(P/(q+'-wowhead.html')).read_text(encoding='utf8');mapper[q]=[]
 for mt in re.finditer(r'new Mapper\(\s*',html):
  obj=DJSON.raw_decode(html[mt.end():])[0]
  for zone in obj.get('objectives',{}).values():
   for lv in zone.get('levels',[]):mapper[q].extend(lv)
for q,npc,name in [('213',1096,'Venture Co. Geologist'),('570',772,'Stranglethorn Tigress'),('97329',268992,'Zimmix Sputterspark'),('97331',268992,'Zimmix Sputterspark')]:assert any(x.get('id')==npc and x.get('name')==name for x in mapper[q])
identities=read(D/'identity-contracts.json')['contracts'];safe=next(c for c in identities if c['id']==97420);assert safe==next(c for c in read(W/'identity-contracts.json')['contracts'] if c['id']==97420);assert safe['field']=='detail';assert safe['englishSHA256']==th(E['97420']['english']['detail']);assert all(t.casefold() in E['97420']['english']['detail'].casefold() for t in safe['englishTerms']);assert all(t in new['97420']['detail'] for t in safe['terms'])
# Genuine held canonical source request/response/index chain is immutable and matches initial proposal.
pp=hold['genuineProposalProvenance'];rq=read(P/pp['rawDeepLRequestFile']);rq=rq.get('request',rq);rs=read(P/pp['rawDeepLResponseFile']);rs=rs.get('structuredContent',rs);ix=read(P/pp['rawDeepLIndexFile']);idx=pp['requestIndex'];assert rq['text'][idx]==E['97420']['english']['objective'];assert rq['targetLangs']==['MY'];assert str(ix[idx]['id'])=='97420' and ix[idx]['field']=='objective' and ix[idx]['englishSHA256']==hold['englishSHA256'];raw=rs['translations'][pp['responseTargetIndex']]['translations'][pp['responseIndex']]['text'];assert raw==hold['rawDeepLProposal'] and th(raw)==pp['rawDeepLSHA256'];assert sha(P/pp['rawDeepLRequestFile'])==pp['rawDeepLRequestSHA256'];assert sha(P/pp['rawDeepLResponseFile'])==pp['rawDeepLResponseSHA256'];assert sha(P/pp['rawDeepLIndexFile'])==pp['rawDeepLIndexSHA256']
resolution=read(W/'npc-identity-resolution.json');assert sha(W/'npc-identity-resolution.json')==hold['sourceEvidenceSHA256'];npcProof={}
for q in ['2687','8679']:
 ref=resolution['currentNpcSources'][q];path=W/ref['file'];assert sha(path)==ref['sha256'];html=path.read_text(encoding='utf8');exact=[DJSON.raw_decode(html[m.end():])[0] for m in re.finditer(r'\$\.extend\(g_npcs\['+q+r'\],\s*',html)];assert exact and all(v==exact[0] for v in exact);assert exact[0]['id']==int(q) and exact[0]['name']==resolution['installedNpcRecords'][q]['S']['1'];npcProof[q]={'name':exact[0]['name'],'HTMLSHA256':sha(path),'exactOwnNpcRecord':'PASS'}
assert resolution['installedNpcRecords']['2687']['10']==resolution['installedNpcRecords']['2687']['11']==[97420];assert resolution['installedNpcRecords']['8679']['10']==resolution['installedNpcRecords']['8679']['11']==[97405];assert all(x['id']==2687 for x in mapper['97420'] if x['point'] in ['start','end']);assert 'Knaz Blunderflame' in E['97420']['english']['objective'];assert new['97420']['objective'] is None
# Actual five independent bad controls against the derived candidate.
contracts=initial['supplementalSourceBoundIdentityProposals']
def check(values):
 for c in contracts:
  q=str(c['id']);f=c['field'];assert c['englishSHA256']==th(E[q]['english'][f]);assert all(t.casefold() in E[q]['english'][f].casefold() for t in c['englishTerms']);assert all(t in values[q][f] for t in c['terms'])
 for term in safe['terms']:assert term in values['97420']['detail']
 assert values['97420']['objective'] is None
check(new);bad=[]
for c in contracts:
 q=str(c['id']);f=c['field'];values=copy.deepcopy(new);old=values[q][f];values[q][f]=old.replace(c['terms'][0],c['negativeControl']['with']);assert values[q][f]!=old
 try:check(values)
 except AssertionError:bad.append({'case':q+'.'+f+' wrong source NPC','result':'rejected'})
 else:raise AssertionError('Wrong target accepted')
for label,text in [('re-enable ambiguous Knaz objective',M['97420']['objective']),('silently substitute Gnaz for Knaz',M['97420']['objective'].replace('Knaz','Gnaz'))]:
 values=copy.deepcopy(new);values['97420']['objective']=text
 try:check(values)
 except AssertionError:bad.append({'case':label,'result':'rejected'})
 else:raise AssertionError('Source conflict enabled')
assert len(bad)==5
assert len(accepted['changes'])==4
for c in accepted['changes']:
 q=str(c['id']);f=c['field'];assert (q,f) in touched;assert c['englishSHA256']==th(E[q]['english'][f]);assert c['priorMyanmarSHA256']==th(M[q][f]);assert c['correctedMyanmarSHA256']==th(new[q][f])
labelReceipt=read(W/'candidate-label-correction.json');history=W/'candidate-history/pre-label-correction/stv_routes/accepted-corrections.json';historical=read(history);assert sha(history)==labelReceipt['oldSHA256']=='be18e1443925ca4a7d7f413ce1f9883d9d3637465680dafdfb58fdc34eb5fd41';assert sha(C/'accepted-corrections.json')==labelReceipt['newSHA256'];assert historical['changes'][3]['decision']==labelReceipt['oldDecision']=='hold unresolved source quantities';assert accepted['changes'][3]['decision']==labelReceipt['newDecision']=='hold unresolved source conflict';historical['changes'][3]['decision']=accepted['changes'][3]['decision'];assert historical==accepted
initialCandidateOtherFour={'edited.json':'0d9ed323cfecc32102cc96f8dee9f93f640e9cd73cedd4cf008d8e7cbda2b4b3','pronunciations.json':'59a7833b64ddd257633376f5ad501bd8d73196d9bfbc09102529d8e71d8b17a6','review-audit.json':'c8d60a9b6e309b410e50a4d368c5d5a31b5fac5e2e2e5e97e5c1fff4aeb7258b','annotation-exceptions.json':'1b8a66918c410c7e30f196a69da2bc219c2322e4a65879723f05edf3a772ba22'};assert all(sha(C/n)==h for n,h in initialCandidateOtherFour.items())
labelCheck={'result':'PASS exact one-leaf derived label correction','file':'accepted-corrections.json','jsonPath':['changes',3,'decision'],'historicalSHA256':sha(history),'reviewedCandidateSHA256':sha(C/'accepted-corrections.json'),'oldValue':labelReceipt['oldDecision'],'newValue':labelReceipt['newDecision'],'everyOtherValueUnchanged':True,'otherFourInitialCandidateFileHashesUnchanged':initialCandidateOtherFour,'rootReceiptSHA256':sha(W/'candidate-label-correction.json'),'reason':'Full objective is held for unresolved NPC source identity conflict; accurate complete reason preserved.'}
for receipt in ['stv_routes-review-raw.json','stv_routes-review-semantic-controls.json']:
 key='rawDeepLProvenance' if receipt.endswith('-raw.json') else 'sourceBoundSemanticControls';assert sha(O/receipt)==initial[key]['receiptSHA256']
after={n:sha(C/n) for n in names};assert before==after;frozenAfter={n:sha(P/n) for n in manifest['sha256']};assert frozenBefore==frozenAfter==manifest['sha256'];assert sha(initialPath)=='5f7c0cdad083320f6cefe7d771ecfb755a1772f10ab431aaf64478275d648270'
report={'result':'PASS','partition':'stv_routes','questIDs':24,'fieldSlots':120,'availableSourceFields':115,'enabledMyanmarFields':114,'newFullFieldHolds':1,'initialReviewSHA256':sha(initialPath),'rereadScope':'Fresh full English/Myanmar reread of the three corrected fields213.detail,570.detail,97328.complete, plus held objective/source-conflict and genuine-proposal review.116 other Myanmar values checked by exact equality to original; no claim of a second new full120-slot linguistic reread.','affectedFields':[{'id':int(q),'field':f,'englishSHA256':th(E[q]['english'][f]),'originalMyanmarSHA256':th(M[q][f]),'candidateMyanmarSHA256':th(new[q][f]),'result':'PASS full corrected bilingual/source identity review' if new[q][f] else 'PASS entire unresolved objective held'} for q,f in touched],
'linguisticReadFindings':['213.detail preserves Gelriz/trade-prince rivalry, Baron Revilgaz, theft/any-means voice and Lake Nazferiti; now names the exact Venture Co. Geologist1096 with one full compound annotation.','570.detail preserves Horde sequence, successful rituals, class marker, claws/pristine-only fang and southeast Mizjah across-river instructions; now names exact Stranglethorn Tigress772. No new item quantities or dialogue added.','97328.complete preserves northern crash/Bloodscalp possession, SIX WEEKS delay, Gromgol tower, snarky letters, driving refusal and sarcastic insurance dismissal; first Zimmix reference now whole canonical Sputterspark268992 with maintained pronunciation.','97420 objective remains fully null for distinct Gnaz2687/Knaz8679 source contradiction. All four unrelated fields equal the separately reviewed author text.'],
'actualCandidateChecks':{'linguisticLint':'PASS','validateFields':24,'canonicalCurrentHashAliases':canonicalAliases,'sourceHTMLReparsed':24,'exactUnchangedFieldValues':116,'paragraphMarkerAndStageChecks':'PASS all three edited fields; held objective separately verified null','twoNewWholePronunciations':'PASS; all original pronunciation entries unchanged; maintained Stranglethorn/Tigress/Venture Co cores conserved','annotationExceptions':'PASS only narrow213.detail.Geologist addition for period-tokenization of whole Venture Co. Geologist; actual whole annotation independently verified','originalRequestResponseIndexHeldProposal':'PASS exact original source and raw hashes; no invented or rewritten response','additionalBadControls':bad,'safe97420DetailIdentity':'PASS corrected author identity and shared root identity agree, English/source hashes and actual candidate terms verified','acceptedCorrectionsGuards':'PASS four changes and source/prior/current hashes'},
'affectedEvidenceChecks':affected,'documentaryLeafCorrections':16,'additionalDerivedLabelCheck':labelCheck,'candidateHashesBefore':before,'candidateHashesAfter':after,'frozenAuthorIntegrity':{'result':'PASS73/73 before and after','manifestSHA256':manifest['manifestSHA256'],'sha256Before':frozenBefore,'sha256After':frozenAfter,'initialReportAndOriginalRawReceiptsUnchanged':'PASS'},'npcIdentityHoldEvidence':{'resolutionSHA256':sha(W/'npc-identity-resolution.json'),'exactOwnNpcPages':npcProof,'commentsUsed':False,'currentLiveResolution':'pending'},'pending':{'nativeMyanmarProofreading':'pending','newPronunciationApproval':'pending','currentLiveForeverVerification':'not tested;97420 conflict unresolved and held','controllerHardwareVerification':'not tested'},'reviewedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'claim':'Independent assisted correction review passed for the exact five candidate files pinned here. Only owned independent-review helper/report written; no author/product/shared mutation.'}
save('stv_routes-correction-review.json',report);print(json.dumps({'result':'PASS','correctedFields':3,'wholeFieldHolds':1,'unaffectedValuesEqual':116,'actualValidateFields':24,'currentHashAliases':canonicalAliases,'negativeControlsRejected':len(bad),'derivedEvidenceFiles':len(affected),'guardedDocumentaryLeaves':16,'frozenFilesUnchanged':73,'candidateHashesAfter':after,'reportSHA256':sha(O/'stv_routes-correction-review.json')}))
