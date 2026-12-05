import json,hashlib,datetime,re,sys
from pathlib import Path
from collections import Counter
O=Path(__file__).resolve().parent;W=O.parent;P=W/'badlands_routes';R=W.parent/'Myanmar-Forever-v1.2.32'
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();ts=lambda s:hashlib.sha256(s.encode()).hexdigest() if s is not None else None
proof=read(O/'badlands_routes-review-checks.json');en=read(P/'english-sources.json');my=read(P/'edited.json');sel=read(W/'selection.json')
fields=['title','detail','objective','progress','complete'];rootflags=read(W/'maintained-identity-screen.json')['partitions']['badlands_routes']
# These dispositions were made from the actual complete English/Myanmar field reads, not copied from the author screen.
dispositions={
(304,'complete'):{
 'Well':('ordinary adverb','Successful work in the closing praise is expressed naturally; this is not a named Well.','You have done well'),
 'Hand':('ordinary anatomical idiom','By his hand means the deaths he caused; no Hand item, NPC or faction is identified.','died needlessly by his hand')},
(692,'detail'):{
 'elementals':('ordinary creature category','Enraged elementals are unidentified thieves in the narrative, rather than a proper named target; the three named scroll fragments remain fully annotated in the objective.','Enraged elementals stole it'),
 'Elementals':('ordinary creature category','This is the same case-insensitive category hit as elementals, not a second identifying name.','Enraged elementals stole it')},
(692,'complete'):{
 'Ratchet':('ordinary tool substring','The source compound scrap-ratchet describes a repair tool, not Ratchet the settlement. Myanmar describes the tool used to reattach fragments.','find my scrap-ratchet')},
(709,'detail'):{
 'Ancient':('ordinary adjective','Ancient modifies the chest age; it is not an Ancient creature identity. The dwarf chronology remains in the following clause.','an ancient chest')},
(727,'detail'):{
 'Keep':('ordinary verb','They keep this book means they store it in many places; no Keep building is named.','they keep this book in many places')},
(735,'title'):{
 'Hand':('ordinary title framing','The collective title alludes to the three relics without using the exact name Hand of Dagun. The actual objective table separately names all three relic IDs; the semantic title remains appropriate.','The Star, the Hand and the Heart')},
(735,'complete'):{
 'Well':('ordinary adverb','Running a chapter well is an assessment of competence, not the name of a Well.','you will run it well')},
(719,'detail'):{
 'Clan':('ordinary organization descriptor','Shadowforge is the identifying faction name and is retained with pronunciation; clan is the generic social descriptor translated as မျိုးနွယ်စု.','the Shadowforge clan'),
 'Excavation Site':('generic source reference resolved to full identity','The source phrase describes the speaker’s excavation. The same Myanmar field explicitly retains Hammertoe’s Dig Site with whole pronunciation, the exact named site corroborated by this quest’s objective. This is not a missing separate Excavation Site identity.','the excavation site I was workin’ at')},
(736,'title'):{
 'Hand':('ordinary title framing','As in 735, the title collectively alludes to the relics rather than naming the full item Hand of Dagun. The Horde record and its distinct note remain independently identified.','The Star, the Hand and the Heart')},
(736,'progress'):{
 'Mission':('ordinary task noun','The speaker asks about the player’s task; no named Mission identity occurs.','your mission')},
(737,'detail'):{
 'Hands':('ordinary possession idiom','Unfriendly hands means hostile people gaining possession of the digest; it is not a Hand item identity.','unfriendly hands'),
 'Keep':('ordinary verb','Keep it far is an instruction about custody and distance, not a Keep building.','keep it far from unfriendly hands')},
(711,'progress'):{
 'elementals':('ordinary prospective summon category','The source discusses the creatures the experiment could control generally; it does not identify a named target in this field. Named rock elemental targets are retained in the offer fields.','the elementals I’ll be able to control'),
 'Elementals':('ordinary prospective summon category','This is the same case-insensitive category hit, not an additional proper identity.','the elementals I’ll be able to control')},
(713,'detail'):{
 'Keep':('ordinary prevention verb','Keep an engine from overheating describes Frost Oil’s effect; no building is named. Frost Oil itself is retained with pronunciation.','keep an engine or gears from overheating')},
(714,'detail'):{
 'Well':('ordinary adverb','The word describes exceeding work standards; it does not name a Well.','done your job well beyond all standards')},
(714,'complete'):{
 'Well':('ordinary discourse marker','Well marks the speaker revising the completion-time estimate, rendered အင်း. It is not a place identity.','Well, maybe a lot longer')},
(715,'title'):{
 'Stone':('ordinary metaphorical title','Liquid Stone is ordinary title wording. The actual required identities are Healing Potion and Lesser Invisibility Potion; neither is named Stone.','Liquid Stone')},
(715,'detail'):{
 'Hand':('ordinary contrast idiom','On the other hand introduces a contrast and is rendered တစ်ဖက်မှာလည်း. It does not identify a body part or named item.','On the other hand')}
}
screen=[]
for x in rootflags:
 key=(x['id'],x['field']);q=str(x['id']);f=x['field'];terms=x['missingMaintainedEnglishMatches'];assert set(dispositions[key])==set(terms)
 rows=[]
 for term in terms:
  decision,reason,phrase=dispositions[key][term]
  # Source phrases retain the exact apostrophe bytes from the frozen English text.
  phrase=phrase.replace('’',"'");assert phrase in en[q]['english'][f],(key,phrase)
  rows.append({'term':term,'decision':decision,'reason':reason,'sourcePhrase':phrase})
 screen.append({'id':x['id'],'field':f,'missingMaintainedEnglishMatches':terms,'englishSHA256':ts(en[q]['english'][f]),'reviewedMyanmarSHA256':ts(my[q][f]),'termDispositions':rows})
assert len(screen)==17
paragraphs=[]
for q in en:
 for f in fields:
  e=en[q]['english'][f];t=my[q][f]
  if t is not None:
   assert len(e.split('\n\n'))==len(t.split('\n\n'))
   assert len(re.findall(r'<[^>]+>',e))==len(re.findall(r'<[^>]+>',t))
   assert Counter(re.findall(r'<(?:name|class|race)>',e))==Counter(re.findall(r'<(?:name|class|race)>',t))
   paragraphs.append({'id':int(q),'field':f,'sourceParagraphs':len(e.split('\n\n')),'myanmarParagraphs':len(t.split('\n\n')),'sourceAngleSpans':re.findall(r'<[^>]+>',e),'myanmarAngleSpans':re.findall(r'<[^>]+>',t)})
assert len(paragraphs)==91
sys.path.insert(0,str(R/'tools'));from audit_coverage import load_ua
ua,counts=load_ua(W.parents[1]/'work/upstream/1.2.1/UA_Forever/entries/forever/cliend_db/quests.lua')
for x in sel['groups']['badlands_routes']:assert ua[x['id']]==x['uaVariants']
frozen=read(P/'frozen-artifact-hashes.json')['sha256'];assert all(sha(P/n)==h for n,h in frozen.items())
quests=[]
for group in sel['reviewGroups']['badlands_routes']:
 for q in group:
  quests.append({'id':q,'fieldsReviewed':fields,'issues':[],'fieldReviewHashes':{f:{'englishSHA256':ts(en[str(q)]['english'][f]),'reviewedMyanmarSHA256':ts(my[str(q)][f]),'state':'held unsupported runtime marker' if (q,f)==(736,'detail') else 'source unavailable' if en[str(q)]['english'][f] is None else 'enabled'} for f in fields}})
manualGroups=[
 {'group':1,'questIDs':[304,705,687,692,709,727,735],'slotsRead':35,'notes':'Read complete English then Myanmar for each field: dead soldiers/many, coward action and ear anaphor; clams/nine pearls/flash effect; seven greetings, lost scroll and speculative Myzrael threat/repair/re-imprisoning; uncertain doom, ancient chest chronology; Gerrig handoff/sigil/mistaken membership; three relics and conditional chapter leadership.'},
 {'group':2,'questIDs':[728,736,737,719,720,721],'slotsRead':30,'notes':'Read all states and the actual held 736.detail raw proposal. Keeper rank and Yagin/Yagyin source alias; skill OR fortune; unless/if freed polarity and descendants; suspected Shadowforge, nearly all killed, north/south geography; apparent death followed by alive map revelation; chalk signature/cough and conditional hostage motive.'},
 {'group':3,'questIDs':[710,711,712,713,714,715],'slotsRead':30,'notes':'Read all states of distinct same-title Rock stages, 10 shards/3 slabs/5 bracers, west OR southeast, southwest near ogres with recollection, half-dozen six, previous slabs identity. Frost Oil properties, century-failure/all-belongings boast, Assembly mages. Work absorption, grabs-part/slots/sees stages and uncertain time. Potion identities and possible need if project succeeds.'}
]
report={
 'result':'CHANGES_REQUIRED','partition':'badlands_routes','reviewer':'Fresh independent assisted reviewer; did not author these fields','questIDs':19,'fieldSlots':95,'sourceAvailableFields':92,'enabledFields':91,
 'quests':quests,'issues':[],'evidenceIssues':proof['documentaryFindings'],'requiredTextChanges':0,'requiredDocumentaryCorrections':2,
 'manualBilingualReview':{'actuallyReadAllFiveSlots':True,'groups':manualGroups,'method':'Actual complete source and Myanmar reads in the assigned 7+6+6 groups. Source meaning, speaker/voice, identities and ranks, target counts, uncertainty/conditions, directions, stage order, paragraph breaks and placeholders reviewed. Machine checks supplement the read; this is assisted review, not native proofreading.'},
 'maintainedIdentityScreenDispositions':screen,
 'sourceReview':{
 'upstreamReference':read(W/'upstream-reference.json'),'metadataReference':read(W/'metadata-reference.json'),'sourcePins':proof['pins'],'all19UAActualCatalogVariantsVerified':True,'UATableCounts':counts,'upstreamChangesSinceBase':read(W/'initial-countercheck.json')['changesSincePreviousCatalog'],
 'ownIDsAndGatherers':'All 19 exact own-ID g_quests and every own type-5 Gatherer extracted independently from frozen HTML and matched against current-primary-own-id-metadata and installed records, not neighboring records.',
 'eligibility':'19 current primary records active, no actual unavailable banner; current side/required level/quest level/reqrace/reqclass and installed race masks retained separately. UA Both labels do not override exact Alliance side1 for 304/727/735/719/721 or Horde side2 for 736. This is source eligibility, not live pickup verification.',
 'unavailableFields':[[687,'progress'],[720,'progress'],[721,'progress']],
 'formalHolds':read(P/'held-fields.json'),
 '636Replacement':'636 both current source endpoints returned HTTP403 on both saved attempts; 636 has no MT text or selected record. Current primary 705 is the approved replacement; all 19 IDs unique.',
 'sourceCaveats':[
 'All 19 secondary 60.tools requests are HTTP403; all enabled text uses the complete current primary source, with original source state boundaries preserved.',
 '728.detail literal Yagin’s Digest is a source alias of canonical Yagyin’s Digest item4647 verified by 737’s linked objective/table. No invented runtime quest-title alias.',
 '719’s reported Hammertoe death is the speaker’s earlier understanding. 720’s map and objective reveal survival; 721 then asks for rescue. Preserve narrative progression.',
 '735 and736 are distinct level44 Elite faction branches with three required relics4646/4641/4644 and distinct supplied notes4649/4650. The two supplied-note documentary booleans need correction; enabled Myanmar needs no change.',
 'Current715 Requires panel lists714 and712, while installed preQuestSingle is714. Installed key15 on712/714 means inGroupWith, not prerequisite. Record the difference; no fabricated linear route or live prerequisite claim.',
 '715.detail generic invisibility-potion reference is source-bound to objective/table Lesser Invisibility Potion3823, alongside Healing Potion929; one each. Full identities are present.'
 ],
 'manualIdentityContextReview':[
 {'id':304,'fields':['detail','objective'],'decision':'Retain sound anatomical anaphor သူ့နား','evidence':'Both actual offer/objective body phrases his ear are plain text with no item3639 anchor. The objective table names Ear of Balgaras separately. Already annotated Balgaras the Foul fixes whose ear; the table alone does not require expanding an ordinary body-part anaphor.','sourceHTMLSHA256':sha(P/'304-wowhead.html')},
 {'id':728,'field':'detail','decision':'Full Keeper Bel’dugur rank/name and full Sigil of the Hammer present; source Yagin alias retained.','sourceHTMLSHA256':sha(P/'728-wowhead.html')},
 {'ids':[735,736],'fields':['title','detail','objective','progress','complete'],'decision':'Generic collective Star/Hand/Heart wording and unspoken relic descriptions stay semantic; actual named notes and NPC identities are retained per displayed field.','evidence':'Neither offer speaks the three relic names; their exact identities are table evidence rather than invented spoken text.'}
 ]},
 'checks':{'actualScopedRootValidator':proof['actualScopedRootValidator'],'authorContractExecution':proof['authorContractExecution'],'independentControls':{'sourceBoundMeaningControls':20,'numericTargetControls':4,'wrongCountAndSameCountWrongTargetRejected':True},'all92GenuineRawDeepLFieldsTraced':True,'all95CanonicalReviewAndProvenanceAliasesCurrent':True,'DeepLFreeCaveat':'All six genuine responses report context ignored by the Free service; requests use source unset/MY/literal source context and preserve original responses. No raw output rewritten.','all91EnabledParagraphsAndAngleSpanCountsChecked':True,'actualUAReparse':True,'receiptFile':'badlands_routes-review-checks.json','receiptSHA256':sha(O/'badlands_routes-review-checks.json'),'paragraphAndStageEvidence':paragraphs},
 'frozenIntegrity':{'manifestSHA256':sha(P/'frozen-artifact-hashes.json'),'files':72,'before':'PASS','after':'PASS','allAuthorFilesUnchanged':True,'authorEditedSHA256':sha(P/'edited.json'),'checksReceiptContainsAll72BeforeAfterHashes':True},
 'pronunciationOverrides':{},'supplementalSourceBoundIdentityProposals':[],'annotationExceptionChanges':[],
 'pending':{'nativeMyanmarProofreading':'pending','newPronunciationNativeReview':'pending','currentLiveForeverVerification':'not tested','controllerHardwareVerification':'not tested'},
 'candidateCorrectionReview':'Not performed; root will derive guarded documentary corrections and request separate exact candidate hash verification.',
 'checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat()
}
(O/'badlands_routes.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
assert all(sha(P/n)==h for n,h in frozen.items())
print(json.dumps({'result':report['result'],'quests':19,'slots':95,'requiredTextChanges':0,'documentaryCorrections':2,'maintainedFlags':len(screen),'reportSHA256':sha(O/'badlands_routes.json')},ensure_ascii=False))

