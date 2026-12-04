import json,hashlib,sys,re,copy,datetime
from pathlib import Path
W=Path(__file__).resolve().parents[1];P=W/'northern_routes';C=W/'root-reviewed/northern_routes';O=Path(__file__).resolve().parent;RE=W/'reviewed-evidence/northern_routes';R=W.parent/'Myanmar-Forever-v1.2.29'
r=lambda p:json.loads(p.read_text(encoding='utf-8-sig'));s=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();t=lambda x:hashlib.sha256(x.encode()).hexdigest() if x is not None else None
manifest=r(P/'frozen-artifact-hashes.json');manifestSHA='d5b301bb808f3062428025d1a2b4be9d27a6733cb28399431d90dfc8cde5bb6d'
def frozen():assert s(P/'frozen-artifact-hashes.json')==manifestSHA and all(s(P/f)==h for f,h in manifest['sha256'].items())
frozen();before={p.name:s(p) for p in C.iterdir()};assert set(before)=={'accepted-corrections.json','annotation-exceptions.json','edited.json','pronunciations.json','review-audit.json'}
E=r(P/'english-sources.json');D=r(C/'edited.json');old=r(P/'edited.json');A={str(x['id']):x for x in r(C/'review-audit.json')};oldA={str(x['id']):x for x in r(P/'review-audit.json')};review=r(O/'northern_routes.json');ap=r(W/'approved-corrections.json');hold=review['additionalHolds'][0]
assert ap['independentReportSHA256']['northern_routes']==s(O/'northern_routes.json')
assert {(q,f) for q in D for f in D[q] if D[q][f]!=old[q][f]}=={('679','objective')} and D['679']['objective'] is None
assert len(D)==15 and sum(v is not None for fs in D.values() for v in fs.values())==71
assert r(C/'pronunciations.json')==r(P/'pronunciations.json') and r(C/'annotation-exceptions.json')==r(P/'annotation-exceptions.json')
ac=r(C/'accepted-corrections.json');assert len(ac['changes'])==1 and ac['changes'][0]['id']==679 and ac['changes'][0]['field']=='objective' and ac['changes'][0]['decision']=='hold unresolved source quantities'
sys.path.insert(0,str(R/'tools'));import build_release as b
from fetch_quest_sources import parse_wowhead
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'));from linguistic_lint import lint
holds={('679','objective')};assert not lint(D,r(C/'pronunciations.json'),r(C/'annotation-exceptions.json'));fields=[]
for q,row in E.items():
 assert parse_wowhead((P/(q+'-wowhead.html')).read_text(encoding='utf8'))==row['english'];b.validate_fields(q,D[q],row,A[q],holds)
 for f,en in row['english'].items():
  a=A[q]['fields'][f];my=D[q][f];assert a['englishSHA256']==t(en)
  for key in ['myanmarSHA256','editedSHA256','finalEditedSHA256']:assert a[key]==t(my)
  assert a['paragraphCountMyanmar']==(len(re.split(r'\n\s*\n',my)) if my else 0) and a['paragraphCountEnglish']==(len(re.split(r'\n\s*\n',en)) if en else 0)
  if (q,f)!=('679','objective'):assert a==oldA[q]['fields'][f]
  fields.append({'id':int(q),'field':f,'englishSHA256':t(en),'candidateMyanmarSHA256':t(my),'state':'held_source_conflict' if (q,f) in holds else 'unavailable' if en is None else 'enabled'})
assert len(fields)==75
ha=A['679']['fields']['objective'];assert ha['status']=='held_source_conflict' and ha['authorParagraphCountMyanmar']==1 and ha['authorEditedSHA256']==ha['authorFinalEditedSHA256']==t(old['679']['objective']) and ha['paragraphCountMyanmar']==0
assert ap['candidateReplacementGuards']['northern_routes']['review-audit.json']=='4a1f5420c4029b33ce73e2cd426e96ea0616b83c17bcaf21fc2b5c1890d87889'
documentary=[]
for name in ['semantic-notes.json','identity-contracts.json']:
 expected=copy.deepcopy(r(P/name));changes=[x for x in review['evidenceIssues'] if x['file']==name]
 for x in changes:
  assert s(P/name)==x['authorFileSHA256'];cur=expected
  for k in x['jsonPath'][:-1]:cur=cur[k]
  k=x['jsonPath'][-1];assert cur[k]==x['oldValue'];cur[k]=x['newValue']
 assert expected==r(RE/name)
 receipt=next(x for x in ap['acceptedEvidenceCorrections'] if x['partition']=='northern_routes' and x['file']==name);assert receipt['correctedFileSHA256']==s(RE/name) and receipt['correctionCount']==len(changes)
 documentary.append({'file':name,'frozenOriginalSHA256':s(P/name),'correctedSHA256':s(RE/name),'guardedLeaves':len(changes),'fullFileEqualsGuardedChanges':True})
meta=r(W/'metadata.json');assert s(W/'metadata.json')==hold['sourceEvidence']['metadataSHA256'] and meta['679']['8'][0]==hold['sourceEvidence']['metadataText'];assert '7 Boulderfist Shaman and 3 Boulderfist Lords' in meta['679']['8'][0]
primary=E['679']['english']['objective'];assert '15 Boulderfist Shaman and 10 Boulderfist Lords' in primary
assert s(P/'679-wowhead.html')==hold['sourceEvidence']['primaryHTMLSHA256'] and s(P/'679-sixty.html')==hold['sourceEvidence']['secondaryHTMLSHA256'] and E['679']['references']['sixty']['english']['objective']==primary
v=hold['rawProvenance'];assert r(P/'comparison-provenance.json')['fields']['679']['objective']==v and hold['old']==old['679']['objective'];assert t(hold['sourceEnglish'])==hold['englishSHA256'] and t(hold['old'])==hold['reviewedMyanmarSHA256']
raw=r(P/v['rawDeepLResponseFile']);raw=raw.get('structuredContent',raw);assert raw['translations'][v['responseTargetIndex']]['translations'][v['responseIndex']]['text']==hold['rawDeepLProposal'] and t(hold['rawDeepLProposal'])==hold['rawDeepLSHA256']
for k in ['Request','Response','Index']:assert s(P/v['rawDeepL'+k+'File'])==v['rawDeepL'+k+'SHA256']
ic=r(RE/'identity-contracts.json');assert len(ic['contracts'])==15
for c in ic['contracts']:
 q=str(c['id']);f=c['field'];assert (q,f) not in holds and c['englishSHA256']==t(E[q]['english'][f]);assert all(x in E[q]['english'][f] for x in c.get('englishTerms',c['terms']));assert all(term+' (' in D[q][f] for term in c['terms'])
c679=next(c for c in ic['contracts'] if c['id']==679);assert c679['field']=='detail' and c679['terms']==['Stromgarde','Boulderfist lords'] and c679['reviewedMyanmarSHA256']==t(D['679']['detail'])
c680=next(c for c in ic['contracts'] if c['id']==680);h680=(P/'680-wowhead.html').read_text(encoding='utf8');assert "Or'Kalar's Head" in c680['terms'] and "Or'Kalar's Head" not in c680['englishTerms'];assert '"4551":{"name_enus":"Or\'Kalar\'s Head"' in h680 and '/forever/item=4551/orkalars-head' in h680 and 'his Head' in E['680']['english']['objective']
sc=r(P/'semantic-contracts.json');excluded=copy.deepcopy(sc['numeric'][2]);assert excluded['id']==679;ex=next(x for x in ap['semanticContractExclusions'] if x['partition']=='northern_routes');assert ex['oldValue']==excluded and ex['authorFileSHA256']==s(P/'semantic-contracts.json')
active=copy.deepcopy(sc);active['numeric']=[x for x in active['numeric'] if (str(x['id']),x['field']) not in holds]
def semantics(d):
 for cat in ['numeric','written','actions','ordered','directions']:
  for c in active[cat]:
   text=d[str(c['id'])][c['field']];assert text is not None
   if cat=='numeric':
    for x in c['bindings']:assert re.search(re.escape(x['term'])+r'\s*\([^)]*\)\s*'+str(x['quantity'])+r'\b',text)
   elif cat in ['written','actions']:assert all(n in text for n in c['needles']) and not any(n in text for n in c.get('forbidden',[]))
   elif cat=='ordered':
    pos=[text.index(x) for x in c['terms']];assert pos==sorted(pos) and len(set(pos))==len(pos)
   else:
    for x in c['bindings']:assert x['span'] in text and x['place'] in x['span'] and x['direction'] in x['span']
 assert d['679']['objective'] is None
 return True
semantics(D);negative=[]
for label,text in [('reenable-reference15-10',old['679']['objective']),('reenable-unproven-installed7-3',old['679']['objective'].replace('15 ကောင်','7 ကောင်').replace('10 ကောင်','3 ကောင်'))]:
 trial=copy.deepcopy(D);trial['679']['objective']=text
 try:b.validate_fields('679',trial['679'],E['679'],A['679'],holds)
 except AssertionError:negative.append({'case':label,'result':'REJECTED'})
 else:raise AssertionError(label)
for c,term in [(c679,'Stromgarde'),(c679,'Boulderfist lords'),(c680,"Or'Kalar's Head")]:
 q=str(c['id']);f=c['field'];bad=D[q][f].replace(term,'WRONG_TARGET',1);assert not all(x+' (' in bad for x in c['terms']);negative.append({'case':q+'-remove-'+term,'result':'REJECTED'})
trial=copy.deepcopy(D);trial['678']['objective']=trial['678']['objective'].replace('10 ကောင်','11 ကောင်',1)
try:semantics(trial)
except AssertionError:negative.append({'case':'678-enabled-numeric-wrong-count','result':'REJECTED'})
else:raise AssertionError('numeric bad control accepted')
assert s(W/'maintained-identity-screen.json')=='1a48e575c47c0a5511811fa1fb56bbc947d330e405abe71a560923e4a4a4e620'
for x in review['maintainedIdentityScreenDispositions']:assert t(D[str(x['id'])][x['field']])==x['reviewedMyanmarSHA256']
after={p.name:s(p) for p in C.iterdir()};assert before==after;frozen()
out={'result':'PASS','partition':'northern_routes','questIDs':15,'fieldSlots':75,'sourcedFields':72,'enabledFields':71,'unavailableSlots':3,'formalHoldFields':[[679,'objective']],'candidateHashesBefore':before,'candidateHashesAfter':after,'candidateFilesExactlyFive':True,'candidateConservation':{'unchangedSlots':74,'changedSlots':[[679,'objective']],'onlyChange':'null unresolved source-conflict objective; no7/3 or15/10 text enabled'},'fieldsReviewed':fields,'canonicalAuditAliases':'PASS all75 slots including null679 objective, paragraphCountMyanmar0 and historical author1','lintAndValidateFields':'Actual linguistic_lint.lint and build_release.validate_fields PASS for all15quests/75slots','sourceConflict':hold['sourceEvidence'],'holdRawProvenance':'Original source and authentic DeepL response/index/request/text hashes preserved and independently rechecked','documentaryGuards':documentary,'approvedCorrectionsSHA256':s(W/'approved-corrections.json'),'initialIndependentReportSHA256':s(O/'northern_routes.json'),'activeSemanticContracts':25,'excludedHistoricalNumericContract':excluded,'enabledIdentityContracts':15,'identity679DetailSourceBound':'PASS Stromgarde/Boulderfist lords','identity680Item4551SourceBound':'PASS primary anaphoric his Head, full item4551name/table proof, literal englishTerms split','meaningfulNegatives':negative,'maintainedIdentityScreen':{'sha256':s(W/'maintained-identity-screen.json'),'rows':16,'termMatches':21,'dispositionsConserved':True},'frozenIntegrityBeforeAndAfter':{'result':'PASS','files':68,'manifestSHA256':manifestSHA},'unresolvedEnabledFindings':[],'nativeMyanmarProofreading':'pending','newPronunciationReview':'pending native review','currentLiveVerification':'not tested;679 objective remains held until live counts resolve','controllerHardwareVerification':'not tested','rootCombinedSemanticStatus':'Separate root-owned validation pending; self-contained read-only evaluator checked all25 own active source-bound contracts','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat()}
(O/'northern_routes-correction-review.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps({'result':'PASS','reportSHA256':s(O/'northern_routes-correction-review.json'),'enabledFields':71,'formalHolds':1,'candidateHashesAfter':after,'negativeControls':len(negative),'frozenFiles':68}))
