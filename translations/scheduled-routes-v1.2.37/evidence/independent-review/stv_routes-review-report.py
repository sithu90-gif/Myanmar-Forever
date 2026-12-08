from pathlib import Path
import json,hashlib,re,copy,datetime,sys
ROOT=Path.cwd();W=ROOT/'work/afternoon-2026-12-08';P=W/'stv_routes';O=W/'independent-review';R=ROOT/'work/Myanmar-Forever-v1.2.37'
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
th=lambda t:hashlib.sha256(t.encode()).hexdigest() if t is not None else None
save=lambda n,v:(O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
E=read(P/'english-sources.json');M=read(P/'edited.json');B=read(P/'source-boundaries.json');prov=read(P/'comparison-provenance.json');manifest=read(W/'frozen-author-manifests.json')['partitions']['stv_routes'];assert {f:sha(P/f) for f in manifest['sha256']}==manifest['sha256']
PN={'Venture Co. Geologist':'ဗန်ချာ ကို ဂျီအော်လဂျစ်စ်တ်','Stranglethorn Tigress':'စထရန်းဂယ်လ်သော်န် တိုက်ဂရက်စ်'}
changes=[('213','detail','Venture Co. (ဗန်ချာ ကို) ဘူမိဗေဒပညာရှင်တွေ','Venture Co. Geologist (ဗန်ချာ ကို ဂျီအော်လဂျစ်စ်တ်) ဘူမိဗေဒပညာရှင်တွေ','The source Venture Co. geologists are the identifying creature/target Venture Co. Geologist NPC1096 in this exact quest mapper. Retain and annotate its whole English identity once in this field; the current organization-only annotation plus translated profession loses the complete recognizable target name.','Venture Co. geologists',1096),('570','detail','တွေနဲ့အတူ Pristine Tigress Fang','တွေနဲ့အတူ Stranglethorn Tigress (စထရန်းဂယ်လ်သော်န် တိုက်ဂရက်စ်) ဆီက Pristine Tigress Fang','Source Tigress fang identifies the actual Stranglethorn Tigress NPC772 in this own quest mapper. Current Myanmar names the fang item but omits the recognizable creature name. Retain the creature whole identity and maintained Stranglethorn/Tigress cores without changing the pristine-only condition or adding a quantity.','Tigress fang',772),('97328','complete','Zimmix (ဇင်းမစ်စ်)','Zimmix Sputterspark (ဇင်းမစ်စ် စပတာစပတ်ခ်)','This completion field first introduces the source short name Zimmix. Exact current97329/97331 mapper and installed NPC268992 establish Zimmix Sputterspark; no full name is established in this displayed field. Apply the same complete canonical name and maintained compound phonetic already used in97329.complete and97331.title.','Zimmix',268992)]
issues={};candidate=copy.deepcopy(M);supp=[]
for q,f,oldfrag,newfrag,reason,enTerm,npc in changes:
 old=M[q][f];assert old.count(oldfrag)==1;new=old.replace(oldfrag,newfrag);candidate[q][f]=new
 issue={'field':f,'englishSHA256':th(E[q]['english'][f]),'reviewedMyanmarSHA256':th(old),'old':old,'new':new,'proposedFullField':new,'reason':reason,'sourceHTMLSHA256':E[q]['sourceHTMLSHA256'],'sourceEvidence':{'englishPhrase':enTerm,'exactNPCID':npc,'primaryMapperFile':('97329-wowhead.html' if q=='97328' else q+'-wowhead.html'),'primaryMapperSHA256':E['97329' if q=='97328' else q]['sourceHTMLSHA256']}}
 issues.setdefault(q,[]).append(issue)
 term={'213':'Venture Co. Geologist','570':'Stranglethorn Tigress','97328':'Zimmix Sputterspark'}[q]
 supp.append({'id':int(q),'field':f,'englishTerms':[enTerm],'terms':[term],'englishSHA256':th(E[q]['english'][f]),'reviewedMyanmarSHA256':th(old),'proposedMyanmarSHA256':th(new),'myanmarSHA256':th(new),'sourceHTMLSHA256':E[q]['sourceHTMLSHA256'],'sourceEvidence':reason,'negativeControl':{'replace':term,'with':{'213':'Venture Co. Enforcer','570':'Shadowmaw Panther','97328':'Wendel Mathers'}[q],'expected':'reject wrong source target even while quantities/placeholders remain unchanged'}})
# Independently verify the newly preserved exact NPC source tables; comments are unused.
resolution=read(W/'npc-identity-resolution.json');D=json.JSONDecoder();npcproof={}
for q in ['2687','8679']:
 ref=resolution['currentNpcSources'][q];path=W/ref['file'];assert sha(path)==ref['sha256'];html=path.read_text(encoding='utf8');records=[D.raw_decode(html[m.end():])[0] for m in re.finditer(r'\$\.extend\(g_npcs\['+q+r'\],\s*',html)];assert records and all(x==records[0] for x in records);obj=records[0];expected={'2687':'Gnaz Blunderflame','8679':'Knaz Blunderflame'}[q];assert obj['id']==int(q) and obj['name']==expected
 gathers=[]
 for m in re.finditer(r'WH\.Gatherer\.addData\(\s*1\s*,\s*16\s*,\s*',html):
  data=D.raw_decode(html[m.end():])[0]
  if q in data:gathers.append(data[q])
 assert gathers and all(x['name_enus']==expected for x in gathers);npcproof[q]={'name':expected,'sha256':sha(path),'exactG_npcsAndType1Gatherer':'PASS','URL':ref['url']}
assert resolution['installedNpcRecords']['2687']['10']==resolution['installedNpcRecords']['2687']['11']==[97420]
assert resolution['installedNpcRecords']['8679']['10']==resolution['installedNpcRecords']['8679']['11']==[97405]
q='97420';f='objective';p=prov['fields'][q][f];rr=read(P/p['rawDeepLResponseFile']);rr=rr.get('structuredContent',rr);raw=rr['translations'][p['responseTargetIndex']]['translations'][p['responseIndex']]['text'];assert th(raw)==p['rawDeepLSHA256']
hold=dict(id=97420,field=f,englishSHA256=th(E[q]['english'][f]),reviewedMyanmarSHA256=th(M[q][f]),proposalSHA256=th(M[q][f]),canonicalEnglish=E[q]['english'][f],proposedMyanmar=M[q][f],rawDeepLProposal=raw,reason='Unresolved NPC identity conflict: English objective and installed S8 name Knaz Blunderflame8679, but exact current quest mapper and installed quest start/end bind Gnaz Blunderflame2687. Exact current NPC pages and installed NPC quest lists prove distinct identities. No sanitized live evidence resolves the contradiction. Hold the entire objective; do not silently replace Knaz with Gnaz or treat them as a spelling alias.',sourceHTMLSHA256=E[q]['sourceHTMLSHA256'],sourceEvidenceFile='npc-identity-resolution.json',sourceEvidenceSHA256=sha(W/'npc-identity-resolution.json'),genuineProposalProvenance=dict(p,rawDeepLRequestSHA256=sha(P/p['rawDeepLRequestFile']),rawDeepLResponseSHA256=sha(P/p['rawDeepLResponseFile']),rawDeepLIndexSHA256=sha(P/p['rawDeepLIndexFile'])),resolutionNeeded='Current sanitized client objective/turn-in capture or authoritative corrected source tying the objective name to the actual NPC ID.',nativeMyanmarProofreading='pending',currentLiveVerification='not tested')
candidate[q][f]=None
# Narrow documentary corrections preserve frozen author files and their historical claims.
evidence=[]
def ev(file,path,new,reason,source):
 d=read(P/file);v=d
 for k in path:v=v[k]
 assert v!=new
 evidence.append({'file':file,'authorFileSHA256':sha(P/file),'jsonPath':path,'oldValue':v,'newValue':new,'sourceEvidence':source,'reason':reason})
def wrongNpc(v,path,file):
 if isinstance(v,dict):
  for k,x in v.items():wrongNpc(x,path+[k],file)
 elif isinstance(v,list):
  for i,x in enumerate(v):wrongNpc(x,path+[i],file)
 elif isinstance(v,str) and 'Shadowmaw Panther772' in v:
  ev(file,path,v.replace('Shadowmaw Panther772','Shadowmaw Panther684/Elder Shadowmaw Panther1713 and Stranglethorn Tigress772'),'Exact own mapper assigns772 to Stranglethorn Tigress, not Shadowmaw Panther; correct the NPC attribution only.','570-wowhead.html SHA256 '+E['570']['sourceHTMLSHA256']+'; actualMapperRecords NPC684/1713 Shadowmaw Panther variants, NPC772 Stranglethorn Tigress.')
for fn in ['source-boundaries.json','source-sanity.json','semantic-notes.json','review-audit.json']:wrongNpc(read(P/fn),[],fn)
# Source-aware disposition reasons must describe the actual use, including non-interjection well.
screen=read(P/'maintained-identity-screen.json')
for key in ['fields','maintainedIdentityScreenDispositions']:
 for i,row in enumerate(screen[key]):
  if (row['id'],row['field']) in [(189,'detail'),(569,'complete')]:
   for j,t in enumerate(row['termDispositions']):
    if t['term']=='Well':
     reason="Source 'well' modifies compensation in 'I'll compensate you well', rendered ကောင်းကောင်းပေးမယ်; it is not a discourse interjection or a named Well object." if row['id']==189 else "Source 'Well done' commends performance, rendered တော်တယ်; this is not a greeting/interjection or a named Well object."
     ev('maintained-identity-screen.json',[key,i,'termDispositions',j,'reason'],reason,'Replace the incorrect discourse-interjection explanation with the actual source use; no translation change.',str(row['id'])+'.'+row['field']+' EnglishSHA256 '+th(E[str(row['id'])]['english'][row['field']]))
# Move the held objective identity assertion onto an unaffected, exact-source-supported field.
identity=read(P/'identity-contracts.json');ci=next(i for i,c in enumerate(identity['contracts']) if c['id']==97420);replacement={'field':'detail','terms':['Thousand Needles','Venture Co.'],'englishTerms':['Thousand Needles','Venture Co'],'englishSHA256':th(E['97420']['english']['detail'])}
for k,v in replacement.items():ev('identity-contracts.json',['contracts',ci,k],v,'97420 objective is formally held for distinct NPC identity conflict. Keep this quest source identity coverage on the unaffected detail containing Thousand Needles and Venture Co; never assert a held objective is enabled.',hold['reason']+' Detail sourceHTMLSHA256 '+E['97420']['sourceHTMLSHA256'])
s=read(P/'semantic-contracts.json');exclusions=[]
for cat in ['numeric','ordered']:
 for i,c in enumerate(s[cat]):
  if c['id']==97420 and c['field']=='objective':exclusions.append({'file':'semantic-contracts.json','authorFileSHA256':sha(P/'semantic-contracts.json'),'category':cat,'index':i,'oldValue':c,'reason':'97420.objective full-field source conflict hold; do not assert enabled text contracts on a null field.','englishSHA256':th(E['97420']['english']['objective']),'reviewedMyanmarSHA256':th(M['97420']['objective'])})
# Fresh per-term review of every root broad-screen flag; all other slots explicitly included.
broad={(str(x['id']),x['field']):x['missingMaintainedEnglishMatches'] for x in read(W/'maintained-identity-screen.json')['partitions']['stv_routes']};dispositions=[]
for q,fields in M.items():
 for f,my in fields.items():
  en=E[q]['english'][f];terms=broad.get((q,f),[]);td=[]
  for t in terms:
   lo=t.casefold();decision='ordinary contextual word translated';reason=''
   if lo in ['trolls','goblins','ogres']:
    singular={'trolls':'Troll','goblins':'Goblin','ogres':'Ogre'}[lo];decision='canonical singular English identity with Myanmar plural';reason=singular+' is retained with its whole maintained pronunciation and Myanmar plural particles in this field; source plural is not a different identity.'
   elif lo=='ogre' and q=='569' and f=='objective':decision='metadata-backed full target identities retained';reason='Exact own table binds Ogre Brutes to Mosh\'Ogg Brute1142 and Ogre Witch Doctors to Mosh\'Ogg Witch Doctor1144; Myanmar keeps both full names and separate10/5 counts.'
   elif lo=='ancient':reason='Ancient modifies glyphs in the stage direction; it is not a named Ancient creature.'
   elif lo=='grant':reason='Grant is the gods giving their blessing, not NPC Grant.'
   elif lo=='keep':reason='Keep is the ordinary verb '+('maintaining a full drink' if q=='98463' else 'lowering the voice')+', not a named Keep building.'
   elif lo=='well':
    reason={('189','detail'):'Well describes how generously Kebok will compensate; ကောင်းကောင်းပေးမယ် preserves that adverb.',('97420','progress'):'Well introduces the renewed greeting; Myanmar အိုး carries the discourse opening.',('97420','complete'):'Well introduces the retraction of impossible ocean-wide propulsion; အင်း တကယ်တော့ မဟုတ်ပါဘူး retains it.',('97331','detail'):'Well is a hesitation before admitting repeat capture is possible; အင်း preserves it.',('569','complete'):'Well done is commendation, retained by တော်တယ်.',('571','detail'):'Well worth the hunt expresses value, retained by တန်ပါလိမ့်မယ်.',('573','detail'):'As well means also, retained by လည်း.',('95773','progress'):'Well-armed describes the naga equipment, retained by လက်နက်စုံ.'}[(q,f)]+' No named Well object is present.'
   elif lo=='mining':reason='This is Venture Company extraction activity, not an introduced player Mining profession identity; Venture Company remains English with its maintained phonetic.'
   elif lo=='stone':reason='Stone is an anaphoric material reference to the strange blue crystals, not a separate named Stone identity.'
   elif lo=='hands':reason='Had their hands on it is possession by Bloodscalp trolls, retained by လက်ထဲ ရောက်ခဲ့တာ; no item Hands is named.'
   elif lo=='hand':reason='Hand it over commands giving the key, retained by ပေးသာပေးလိုက်; no Hand entity is named.'
   elif lo=='cooking':reason='Cooking describes camp meal preparation and the pot function, not a player profession UI requirement or an item named Cooking.'
   elif lo=='ran':reason='Ran describes the child escaping the weeds, retained by ထွက်ပြေးခဲ့; no NPC Ran is named.'
   elif lo=='mission':reason='Mission describes the supply assignment to Stonard; the place name is independently retained, and Mission is not a named entity.'
   else:raise AssertionError((q,f,t))
   mt=re.search(r'(?<![A-Za-z])'+re.escape(t)+r'(?![A-Za-z])',en,re.I);assert mt;phrase=en[max(0,mt.start()-35):min(len(en),mt.end()+65)]
   td.append({'term':t,'decision':decision,'reason':reason,'sourcePhrase':phrase})
  dispositions.append({'id':int(q),'field':f,'missingMaintainedEnglishMatches':terms,'englishSHA256':th(en),'reviewedMyanmarSHA256':th(my),'termDispositions':td})
assert len(dispositions)==120 and len([x for x in dispositions if x['missingMaintainedEnglishMatches']])==28
# In-memory tests of all narrowly proposed target changes and the source-conflict hold.
def extraCheck(values):
 for c in supp:
  assert all(t in values[str(c['id'])][c['field']] for t in c['terms'])
 assert values['97420']['objective'] is None
extraCheck(candidate);bad=[]
for c in supp:
 v=copy.deepcopy(candidate);q=str(c['id']);f=c['field'];v[q][f]=v[q][f].replace(c['terms'][0],c['negativeControl']['with']);assert v[q][f]!=candidate[q][f]
 try:extraCheck(v)
 except AssertionError:bad.append({'case':q+'.'+f+' wrong exact NPC','result':'rejected'})
 else:raise AssertionError('Wrong actor accepted')
for name,t in [('re-enable ambiguous Knaz objective',M['97420']['objective']),('silently substitute Gnaz for Knaz',M['97420']['objective'].replace('Knaz','Gnaz'))]:
 v=copy.deepcopy(candidate);v['97420']['objective']=t
 try:extraCheck(v)
 except AssertionError:bad.append({'case':name,'result':'rejected'})
 else:raise AssertionError('Ambiguous source objective enabled')
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'));from linguistic_lint import lint
pn=read(P/'pronunciations.json');pn.update(PN);exceptions=read(P/'annotation-exceptions.json');exceptionReason='The period in the exact source-backed whole NPC name Venture Co. Geologist splits the structural linter into Venture Co and Geologist tokens. The complete English target is immediately followed by its one whole compound annotation (ဗန်ချာ ကို ဂျီအော်လဂျစ်စ်တ်); Geologist is not separately annotated or a different identity in213.detail.';exceptionAdditions={'213':{'detail':{'Geologist':exceptionReason}}};exceptions.setdefault('213',{}).setdefault('detail',{}).update(exceptionAdditions['213']['detail']);li=lint(candidate,pn,exceptions)
save('stv_routes-review-proposed-controls.json',{'result':'PASS' if not li else 'LINGUISTIC_LINT_FINDINGS','meaningfulBadControls':bad,'linguisticLint':li,'inMemoryOnly':True,'changesAppliedToAuthorOrProduct':False})
if li:print('PROPOSAL LINT',json.dumps(li,ensure_ascii=False))
checks=read(O/'stv_routes-review-checks-receipt.json');notes=[
'Priest79731 riddle remains a conditional clue and optional Hemet report; no fountain solution invented.98463 keeps tavern/race identities and bar voice;189 keeps15 ears and three completion paragraphs;605/600 keep distinct3918/3917 items,10each, northward shores south of ZulKunda, blocked mine versus productive hills.213 keeps coercion/catalyst uncertainty, with whole target identity correction required.97328 keeps northwest/two-toed trail/six-week delay/insurance sarcasm with full Zimmix first-use correction.97420 unrelated detail/progress/complete are sound; whole objective held for NPC conflict.',
'97329 key then97331 escort is distinct, with primitivekey277957, Zimmix268992 and Wharfmaster4631 full rank, panic/please/sarcastic rescue intact.97047 uses key216616 and uniform216617 for Wendel218230;97048 returns to Captain Aransas218229 and preserves she/fib/kitchen-knife sense and four-newline break.210→627→622 retains provided4085, gathered4278 fourloads, provided1987, full Corporal, repair conditions/bonus/skill fallback and unknown slave-boat rumors.97453 preserves SOUTH six weeds, child Herbalism/Alchemist hope, mother ten-year refusal, father BootyBay before child Durotar and mother delivering news.',
'568 and569 are distinct same-title steps:15LashtailRaptors versus10MoshOggBrutes+5WitchDoctors.97386 exact currentHorde/group38required44level and UA-onlyProgress remain explicit; fourtypes3each are table facts, no prose count insertion. Mok exact570→572→571→573 retains8claws+onepristinefang→10feathers worn on armbands→oneperfectsinew fromonlyElderMistvaleGorilla eastBootyBay→HolySpringWater+10Naga; westcoast/south/highbluffs/divinity-as-claim retained.570 needs full tigress target name.95773 keeps10tridents, BrinescaleSkirmishers, seeming uncertainty and coastal danger proof.'
]
result={'result':'CHANGES_REQUIRED','partition':'stv_routes','questIDs':24,'fieldSlots':120,'availableEnglishFields':115,'reviewedEnabledMyanmarFields':115,'proposedEnabledMyanmarFieldsAfterHold':114,'quests':[{'id':int(q),'fieldsReviewed':['title','detail','objective','progress','complete'],'issues':issues.get(q,[])} for q in M],
'additionalHolds':[hold],'pronunciationOverrides':PN,'pronunciationOverrideReasons':{'Venture Co. Geologist':'New compound target identity; Venture Co. core unchanged. Geologist is an assisted editorial phonetic proposal pending native approval.','Stranglethorn Tigress':'New compound target identity using maintained Stranglethorn and the Tigress core already present in Pristine Tigress Fang; pending native approval.'},'annotationExceptionAdditions':exceptionAdditions,'annotationExceptionRemovals':[],
'evidenceIssues':evidence,'semanticContractExclusions':exclusions,'supplementalSourceBoundIdentityProposals':supp,'heldObjectiveReplacementIdentity':dict(id=97420,**replacement,reviewedMyanmarSHA256=th(M['97420']['detail']),sourceHTMLSHA256=E['97420']['sourceHTMLSHA256']),'rootSharedIdentityContractAction':'Root identity-contracts.json contains the same97420 objective contract; derive its replacement using the guarded author identity-contracts documentary leaves, preserving one exact source contract per quest.',
'maintainedIdentityScreenDispositions':dispositions,'rootBroadFlagFields':28,'rootBroadFlagTerms':sum(len(x['termDispositions']) for x in dispositions),'groupsActuallyRead':[{'group':i+1,'ids':ids,'allFiveSlotsActuallyRead':True,'sourceAndBilingualFindings':notes[i]} for i,ids in enumerate(read(W/'selection.json')['reviewGroups']['stv_routes'])],
'checks':checks,'rawDeepLProvenance':{'result':'PASS','actualOriginalRequests':6,'actualOriginalResponses':6,'actualOriginalIndexFiles':6,'availableFieldChains':115,'eachActualRequestTextAccountedExactlyOnce':True,'heldObjectiveGenuineProposal':'Original g1-2 request/response/index11 preserved; rawDeepLSHA256 '+p['rawDeepLSHA256'],'receipt':'stv_routes-review-raw.json','receiptSHA256':sha(O/'stv_routes-review-raw.json')},'sourceBoundSemanticControls':{'result':'PASS','actualScriptExecuted':'stv_routes/check_owned_semantics.py','negativeControlsRejected':91,'receipt':'stv_routes-review-semantic-controls.json','receiptSHA256':sha(O/'stv_routes-review-semantic-controls.json'),'additionalMeaningfulProposedControls':bad},
'npcIdentityConflictEvidence':{'resolutionSHA256':sha(W/'npc-identity-resolution.json'),'exactCurrentNPCProof':npcproof,'installedSnapshotReviewed':True,'commentsUsed':False},'upstreamPin':read(W/'upstream-reference.json'),'installedPin':read(W/'metadata-reference.json'),'sourceCaveats':['All24 current own-ID primary HTML boundaries reparsed;60.tools returned403, so no secondary English substituted.','Five current English Progress states unavailable; all EN/MY remain null.97386 UA-only Progress is not translated from Ukrainian.','UA Both faction labels for97386/95773 differ from current/installed Horde side2, retained as explicit source metadata discrepancy.','97420 objective is a new full-field conflict hold pending current client/authoritative resolution; no Gnaz rewrite proposed.'],
'readArtifactsSHA256':{n:sha(P/n) for n in ['english-sources.json','edited.json','review-audit.json','comparison-provenance.json','held-fields.json','annotation-exceptions.json','pronunciations.json','author-summary.json','source-boundaries.json','semantic-notes.json','source-sanity.json','identity-contracts.json','semantic-contracts.json','maintained-identity-screen.json']},'frozenAuthorIntegrity':{'before':'PASS73/73','after':'PASS73/73','manifestSHA256':manifest['manifestSHA256'],'allFrozenFileSHA256':manifest['sha256']},'pending':{'nativeMyanmarProofreading':'pending; this is independent assisted review, not native certification','newPronunciationApproval':'pending','currentLiveForeverVerification':'not tested; NPC ambiguity unresolved','controllerHardwareVerification':'not tested'},'claim':'Full English/Myanmar reread performed for120slots in3groups of8. Automated receipts supplement that read. Only own independent-review files written; no author/product/shared state mutated. This initial report does not approve root-derived final candidate files.'}
assert not li
assert {f:sha(P/f) for f in manifest['sha256']}==manifest['sha256'];save('stv_routes.json',result)
print(json.dumps({'result':result['result'],'questIDs':24,'fieldSlots':120,'requiredTextFields':sum(len(v) for v in issues.values()),'newFullFieldHolds':1,'documentaryLeaves':len(evidence),'sourceContractExclusions':len(exclusions),'rootFlagFields':28,'rootFlagTerms':result['rootBroadFlagTerms'],'frozenFilesUnchanged':73,'reportSHA256':sha(O/'stv_routes.json')},ensure_ascii=False))
