from pathlib import Path
import json,hashlib,sys,io,contextlib,datetime,copy,re,collections
P=Path(__file__).resolve().parents[3];W=P/'work/morning-2026-12-08';A=W/'gnomeregan_scarlet';C=W/'root-reviewed/gnomeregan_scarlet';O=W/'independent-review';doc=W/'reviewed-evidence/gnomeregan_scarlet/semantic-contracts.json'
j=lambda p:json.loads(p.read_text(encoding='utf-8-sig'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();th=lambda s:hashlib.sha256(s.encode()).hexdigest() if s is not None else None
write=lambda n,d:(O/n).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
manifestSHA='fa3a4850b648b0be5c360eb01794a05d4b0f23f3661a2b26aeb3c77b5d288dc8';priorSHA='379c27f7cdc57b1f0cc1fc62006a59000855853f7867a38084bca66620a87a00'
assert sha(A/'frozen-artifact-hashes.json')==manifestSHA;assert sha(O/'gnomeregan_scarlet.json')==priorSHA;prior=j(O/'gnomeregan_scarlet.json');F=j(A/'frozen-artifact-hashes.json')['sha256']
def frozen():
 assert {n:sha(A/n) for n in F}==F;assert sha(A/'frozen-artifact-hashes.json')==manifestSHA;assert sha(O/'gnomeregan_scarlet.json')==priorSHA
frozen();names=['edited.json','pronunciations.json','review-audit.json','annotation-exceptions.json','accepted-corrections.json'];assert {p.name for p in C.iterdir() if p.is_file()}==set(names);candidateBefore={n:sha(C/n) for n in names};E=j(A/'english-sources.json');old=j(A/'edited.json');new=j(C/'edited.json');proof=j(A/'comparison-provenance.json');au={str(x['id']):x for x in j(C/'review-audit.json')};ap=j(W/'approved-corrections.json')
expected={('2949','complete'),('98300','complete')};changes={(q,f) for q in old for f in old[q] if old[q][f]!=new[q][f]};assert changes==expected
allIssues={(str(row['id']),i['field']):i for row in prior['quests'] for i in row['issues']};assert set(allIssues)==expected
for pair,i in allIssues.items():
 q,f=pair;assert th(old[q][f])==i['reviewedMyanmarSHA256'] and th(E[q]['english'][f])==i['englishSHA256'];assert new[q][f]==i['proposedFullField'] and th(new[q][f])==i['proposedMyanmarSHA256']
assert sha(C/'pronunciations.json')==sha(A/'pronunciations.json') and sha(C/'annotation-exceptions.json')==sha(A/'annotation-exceptions.json')
approvedDoc=next(x for x in ap['acceptedEvidenceCorrections'] if x['partition']=='gnomeregan_scarlet' and x['file']=='semantic-contracts.json');assert sha(doc)==approvedDoc['correctedFileSHA256'];assert sha(A/'semantic-contracts.json')==approvedDoc['authorFileSHA256'];assert ap['semanticContractChanges']==[]
oldsc=j(A/'semantic-contracts.json');newsc=j(doc);guard=approvedDoc['changes'][0];assert guard['jsonPath']==['actions',12,'needles',0] and oldsc['actions'][12]['needles'][0]==guard['oldValue'] and newsc['actions'][12]['needles'][0]==guard['newValue'];reversedsc=copy.deepcopy(newsc);reversedsc['actions'][12]['needles'][0]=guard['oldValue'];assert reversedsc==oldsc
assert ap['independentReportSHA256']['gnomeregan_scarlet']==priorSHA;assert set(ap['acceptedFields']['gnomeregan_scarlet'])=={'2949.complete','98300.complete'}
assert [c for c in ap['additionalSemanticContracts'] if c['id']==2949]==prior['supplementalSourceBoundSemanticProposals'];assert [c for c in ap['additionalIdentityContracts'] if c['id']==98300]==prior['supplementalSourceBoundIdentityProposals']
# Rerun actual original131-control suite with only reviewed candidate input routing,
# exact two edited-provenance pins overlaid in memory, guarded document leaf copy,
# and terminal output redirected to a reviewer-owned receipt. Author source unchanged.
source=A/'check_gnome.py';code=source.read_text(encoding='utf8');transforms=[('D=read(P/"edited.json")','D=read(W/"root-reviewed/gnomeregan_scarlet/edited.json")'),('S=read(P/"semantic-contracts.json")','S=read(W/"reviewed-evidence/gnomeregan_scarlet/semantic-contracts.json")'),('read(P/"review-audit.json")','read(W/"root-reviewed/gnomeregan_scarlet/review-audit.json")'),('V=read(P/"comparison-provenance.json")','V=read(P/"comparison-provenance.json")\nfor q,f in [("2949","complete"),("98300","complete")]:V["fields"][q][f]["editedSHA256"]=th(D[q][f])'),('write("gnome-check-receipt.json",out)', '(W/"independent-review/gnomeregan_scarlet-review-corrected-contracts.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\\n",encoding="utf8",newline="\\n")')]
for before,after in transforms:assert code.count(before)==1;code=code.replace(before,after)
output=io.StringIO();ns={'__file__':str(source),'__name__':'__main__'}
with contextlib.redirect_stdout(output):exec(compile(code,str(source),'exec'),ns)
control=j(O/'gnomeregan_scarlet-review-corrected-contracts.json');assert control['result']=='PASS' and control['negativeControls']==131 and control['negativeControlsPreservingPlayerMarkersAndDigits']==117
write('gnomeregan_scarlet-review-corrected-contract-execution.json',{'result':'PASS','originalScript':str(source),'originalScriptSHA256':sha(source),'inputRoutingChanges':[{'old':a,'new':b} for a,b in transforms],'provenanceOverlay':'Only2949.complete/98300.complete editedSHA256 updated in memory; original provenance and original source remain unchanged. New pins equal exact prior approved proposals.','semanticDocumentSHA256':sha(doc),'stdout':output.getvalue(),'negativeControls':131,'negativeControlsPreservingPlayerMarkersAndDigits':117})
b=ns['b'];lint=ns['lint'];assert not lint(new,j(C/'pronunciations.json'),j(C/'annotation-exceptions.json'))
# Current canonical audit aliases and original genuine raw chains for all110 slots.
slots=[];enabledUnchanged=0;nullUnchanged=0;rawseen=set();holds=j(A/'held-fields.json');hs={(str(h['id']),h['field']) for h in holds}
for q,fs in new.items():
 b.validate_fields(q,fs,E[q],au[q],hs)
 for f,t in fs.items():
  en=E[q]['english'][f];ev=au[q]['fields'][f];v=proof['fields'][q][f];assert ev['englishSHA256']==th(en) and ev['sourceHTMLSHA256']==E[q]['sourceHTMLSHA256']
  for k,value in ev.items():
   if k.casefold() in {'editedsha256','finaleditedsha256','myanmarsha256','readfinaleditedsha256','readmyanmarsha256'}:assert value==th(t),(q,f,k,'Current alias stale')
  if en is None:assert t is None and v['rawDeepLSHA256'] is None
  else:
   req=j(A/v['rawDeepLRequestFile']);ix=j(A/v['rawDeepLIndexFile']);res=j(A/v['rawDeepLResponseFile'])['structuredContent'];i=v['requestIndex'];raw=res['translations'][v['responseTargetIndex']]['translations'][v['responseIndex']]['text'];assert req['text'][i]==en==ix[i]['text'];assert th(raw)==ev['rawDeepLSHA256']==v['rawDeepLSHA256'];key=(v['rawDeepLRequestFile'],i);assert key not in rawseen;rawseen.add(key)
  if t is not None:
   assert len(en.split('\n\n'))==len(t.split('\n\n'));assert collections.Counter(b.TOKENS.findall(t))==collections.Counter(b.TOKENS.findall(en));assert len(re.findall(r'<(?!(?:name|class|race|priest/priestess|sir/madam)>)[^<>]*>',en,re.I))==len(re.findall(r'<(?!(?:name|class|race|priest/priestess|sir/madam)>)[^<>]*>',t,re.I))
  if (q,f) not in expected:
   assert t==old[q][f]
   if t is None:nullUnchanged+=1
   else:enabledUnchanged+=1
  slots.append({'id':int(q),'field':f,'englishSHA256':th(en),'candidateMyanmarSHA256':th(t),'rawDeepLSHA256':v['rawDeepLSHA256'],'currentCanonicalAliases':'PASS','paragraphsMarkers':'PASS' if t is not None else 'null preserved','changed':(q,f) in expected})
assert len(slots)==110 and len(rawseen)==94 and enabledUnchanged==89 and nullUnchanged==19 and len(holds)==3
heldProof=[]
for h in holds:
 q=str(h['id']);f=h['field'];assert new[q][f] is None and h['sourceEnglish']==E[q]['english'][f] and h['rawDeepLSHA256']==proof['fields'][q][f]['rawDeepLSHA256']==th(h['rawDeepLProposal']);heldProof.append({'id':int(q),'field':f,'sourceEnglishSHA256':th(h['sourceEnglish']),'genuineProposalSHA256':th(h['rawDeepLProposal']),'candidate':None,'result':'retained fullhold'})
assert sum(en is None for r in E.values() for en in r['english'].values())==16
suppS=prior['supplementalSourceBoundSemanticProposals'];suppI=prior['supplementalSourceBoundIdentityProposals']
def checksup(values):
 for c in suppS:
  t=values[str(c['id'])][c['field']];assert all(x in t for x in c['terms']) and not any(x in t for x in c.get('forbidden',[]))
 for c in suppI:assert all(x in values[str(c['id'])][c['field']] for x in c['terms'])
checksup(new);neg=[]
for name,q,f,before,after in [('maker replaces ownership','2949','complete','ငါ့ဟာ မဟုတ်ဘူး','ငါ့လက်ရာ မဟုတ်ဘူး'),('full NPC identity lost','98300','complete','Howin Kindfeather (ဟောက်ဝင် ကိုင်းဒ်ဖဲသာ)','Howin (ဟောက်ဝင်)'),('wrong NPC surname','98300','complete','Howin Kindfeather','Howin Wrongfeather')]:
 bad=copy.deepcopy(new);original=bad[q][f];bad[q][f]=original.replace(before,after);assert bad[q][f]!=original
 try:checksup(bad)
 except AssertionError:pass
 else:raise AssertionError('Bad supplemental candidate accepted')
 assert collections.Counter(b.TOKENS.findall(original))==collections.Counter(b.TOKENS.findall(bad[q][f])) and collections.Counter(re.findall(r'\d+',original))==collections.Counter(re.findall(r'\d+',bad[q][f]))
 neg.append({'case':name,'id':int(q),'field':f,'result':'rejected','digitsAndPlayerMarkersPreserved':True})
write('gnomeregan_scarlet-review-corrected-slot-validation.json',{'result':'PASS','fieldSlots':110,'slots':slots,'unchangedEnabledFields':enabledUnchanged,'unchangedNullSlots':nullUnchanged,'sourceAbsentFields':16,'fullHolds':heldProof,'genuineRawFieldsAccountedOnce':len(rawseen),'supplementalControls':neg})
frozen();candidateAfter={n:sha(C/n) for n in names};assert candidateAfter==candidateBefore
fieldreviews=[]
notes={'2949':'Full English/old/corrected completion reread. Nogg now denies ownership literally;2950 context agrees. Sarcastic Gnomeregan judgment, rival-technology question, uncertain stolen Golem plans, Dark Irons revenge and ring segue remain unchanged. Full field matches the sole approved ownership replacement.','98300':'Full English/old/corrected completion reread. Current NPC270637 short Howin resolved to Howin Kindfeather with exact whole maintained pronunciation. Conditional report, northern borders, strategic/bloody Grim Batol history, Wildhammer relations/Thandol Span and thanks to Wetlands/Alliance Menethil remain unchanged.'}
for q,f in sorted(expected):
 i=allIssues[(q,f)];fieldreviews.append({'id':int(q),'field':f,'result':'PASS','fullEnglish':E[q]['english'][f],'priorFullField':old[q][f],'correctedFullField':new[q][f],'englishSHA256':th(E[q]['english'][f]),'priorMyanmarSHA256':th(old[q][f]),'correctedMyanmarSHA256':th(new[q][f]),'sourceHTMLSHA256':E[q]['sourceHTMLSHA256'],'actuallyReread':'entire English, original Myanmar, corrected Myanmar and documented source context','reviewNotes':notes[q]})
report={'result':'PASS','partition':'gnomeregan_scarlet','questIDs':22,'fieldSlots':110,'reviewedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reviewScope':'Affected final review: two entire completion fields and one guarded documentary leaf reread. Other89 enabled fields and19 null slots verified unchanged; no claim of a second full linguistic reread of unchanged fields. Initial independent report contains prior all110slot review.','initialIndependentReportSHA256':priorSHA,'affectedFieldReviews':fieldreviews,'affectedEvidenceChecks':[{'file':'semantic-contracts.json','originalSHA256':sha(A/'semantic-contracts.json'),'reviewedCopySHA256':sha(doc),'approvedCorrectedSHA256':approvedDoc['correctedFileSHA256'],'jsonPath':guard['jsonPath'],'oldValue':guard['oldValue'],'newValue':guard['newValue'],'englishSHA256':guard['englishSHA256'],'result':'PASS; exact single leaf changed, all other document content identical; only one application mechanism used'}],'checks':{'candidateMatchesTwoApprovedFullFieldProposals':'PASS','unchangedEnabledFields':89,'unchangedNullSlots':19,'currentAll110SlotHashAliases':'PASS','genuineRawDeepLFieldsAccountedOnce':94,'formalFullHolds':heldProof,'sourceAbsences':16,'all110LintValidateFields':'PASS','enabledParagraphsPlayerTokensStageMarkers':'PASS','correctedOriginalSourceBoundNegativeSuite':{'result':'PASS','controls':131,'preservingDigitsAndMarkers':117,'receipt':'gnomeregan_scarlet-review-corrected-contracts.json','execution':'gnomeregan_scarlet-review-corrected-contract-execution.json'},'supplementalOwnershipAndHowinGuards':{'result':'PASS','negativeCases':neg},'candidatePronunciationsAndAnnotationExceptions':'unchanged from frozen author; all6271 maintained terms retained; Howin Kindfeather reuses maintained full pronunciation'},'candidateHashesBefore':candidateBefore,'candidateHashesAfter':candidateAfter,'frozen':{'manifestSHA256Before':manifestSHA,'manifestSHA256After':sha(A/'frozen-artifact-hashes.json'),'filesCheckedBefore':80,'filesCheckedAfter':80,'allFrozenArtifactHashes':F,'mismatches':[],'initialReportUnchanged':sha(O/'gnomeregan_scarlet.json')==priorSHA,'authorFilesMutated':False},'receiptHashes':{n:sha(O/n) for n in ['gnomeregan_scarlet-review-corrected-contracts.json','gnomeregan_scarlet-review-corrected-contract-execution.json','gnomeregan_scarlet-review-corrected-slot-validation.json']},'pending':prior['pending'],'scope':'Reviewer-owned correction report/receipts only. No candidate, author, product, Git, state or shared file writes.'}
write('gnomeregan_scarlet-correction-review.json',report);assert {n:sha(C/n) for n in names}==candidateAfter;frozen();print(json.dumps({'result':'PASS','affectedFullFieldsReread':2,'affectedDocumentaryLeaves':1,'unchangedEnabled':89,'unchangedNull':19,'sourceAbsences':16,'holds':3,'originalControls':131,'supplementalControls':3,'candidateHashesAfter':candidateAfter,'reportSHA256':sha(O/'gnomeregan_scarlet-correction-review.json')}))
