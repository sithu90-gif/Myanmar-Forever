from pathlib import Path
import json,hashlib,datetime,re
ROOT=Path.cwd();W=ROOT/'work/morning-2026-12-09';P=W/'stv_routes';O=W/'independent-review'
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ts=lambda t:hashlib.sha256(t.encode('utf8')).hexdigest() if t is not None else None
C=read(O/'stv_routes-review-checks.json');E=read(P/'english-sources.json');M=read(P/'edited.json');S=read(W/'selection.json');groups=S['reviewGroups']['stv_routes'];ids=[q for g in groups for q in g];core=read(W/'maintained-pronunciations.json')
# Independently decided dispositions after reading each actual source and Myanmar field.
D={
(576,'title','Keep'):('ordinary_title_verb','Keep An Eye Out','The verb forms the eye/lookout title pun; no keep building is named.'),
(576,'progress','Hands'):('ordinary_possession_idiom','in the hands of','Hands indicates the Buccaneers possess the eye. The faction is independently retained and annotated.'),
(597,'detail','Keep'):('ordinary_covert_instruction','keep quiet','The camp is told to remain quiet. Keep does not identify a building or faction.'),
(599,'complete','Well'):('ordinary_comparison_idiom','might as well','Part of the suicidal cliff comparison, which is preserved. No water well is referenced.'),
(604,'detail','Mission'):('ordinary_task_noun','mission of extreme importance','This means an extremely important fleet task; the named faction, NPC, shore and items are retained separately.'),
(209,'detail','trolls'):('race_retained_in_compound','Skullsplitter trolls','The field retains Skullsplitter Troll with one whole pronunciation; the Myanmar plural suffix carries the source plural.'),
(209,'detail','Trolls'):('case_duplicate_race_retained','Skullsplitter trolls','Duplicate case match for the retained Skullsplitter Troll compound, with Myanmar plural marking.'),
(209,'progress','Well'):('ordinary_discourse_prompt','Well, have you had any luck?','The two impatient prompts ask about progress and are translated as such.'),
(209,'complete','Well'):('ordinary_discourse_transition','Well, no matter, no matter!','The speaker breaks off a cleaning complaint and dismisses it. The interruption and dismissal remain.'),
(586,'detail','Chief'):('descriptive_role_with_full_NPC','their chief, Ana\'thek the Cruel','The structured/source identifying NPC name is Ana\'thek the Cruel, fully retained. Chief describes his role rather than adding a title to his name.'),
(586,'detail','Tear'):('ordinary_violent_verb','tear off your limbs','The limb-tearing curse is translated; Tear does not identify an item.'),
(586,'detail','Shattered'):('descriptive_adjective_with_item','his shattered armor','The field explicitly says broken/shattered and retains Broken Armor of Ana\'thek, the linked target item3909.'),
(586,'detail','chief'):('case_duplicate_descriptive_role','their chief, Ana\'thek the Cruel','The same chief role is translated alongside the full annotated NPC name.'),
(588,'detail','Chief'):('unnamed_relational_role','my chief','The speaker refers to his chief without naming an additional identity in this field; the role is translated.'),
(588,'detail','Clan'):('unnamed_group_noun','his clan','The clan is an unnamed group related to Yenniku; the loss-to-clan meaning is present.'),
(588,'detail','witchdoctor'):('occupation_with_full_named_NPC','witchdoctor Zanzil the Outcast','The occupation is translated as spirit doctor; full identifying Zanzil the Outcast is independently annotated.'),
(588,'detail','chief'):('case_duplicate_unnamed_role','my chief','Lowercase duplicate for the speaker\'s unnamed chief, translated as leader.'),
(588,'complete','witchdoctor'):('occupation_with_full_named_NPC','a vile and powerful witchdoctor','The already annotated Zanzil the Outcast is described as a vile, powerful spirit doctor. Those descriptors remain.'),
(589,'title','Singing Crystals'):('descriptive_title_framing','The Singing Crystals','The actual target item is Pulsing Blue Shard3911; this title describes singing crystals rather than naming a target of that exact identity.'),
(589,'complete','Well'):('ordinary_praise_and_quality','done well','Both done well and well formed are translated as praise and shape/quality. Neither denotes a named well.'),
(592,'complete','Mission'):('ordinary_rescue_task','completed the mission','The rescue task thought desperate is now completed; ordinary mission wording is translated.'),
(592,'complete','Stone'):('ordinary_inscription_material','etch your tale in stone','Stone is the material for an enduring inscription; no specific named stone is identified.'),
(598,'detail','trolls'):('race_retained_in_compound','Skullsplitter tribe of trolls','The full Skullsplitter Troll compound retains the race with one pronunciation, with Myanmar tribe/group wording.'),
(598,'detail','Trolls'):('case_duplicate_race_retained','Skullsplitter tribe of trolls','Case duplicate of the race retained within the whole Skullsplitter Troll identity.'),
(607,'complete','Well'):('ordinary_praise','well done','Praise for the successful intimidation and collection is translated. No named identity is missing.'),
(617,'detail','Well'):('ordinary_payment_degree','he pays well','The phrase qualifies Groy\'s good payment, which is retained as paying good money.'),
(617,'complete','Well'):('ordinary_praise','Well done','Praise is translated and the supported 10-stalk statement is retained.'),
(623,'complete','Well'):('ordinary_brusque_prompt','Well, whaddaya got for me?','The speaker turns to demanding the delivery; the abrupt prompt remains in Myanmar.'),
(97332,'complete','zeppelin'):('generic_hypothetical_transport','Did a zeppelin crash?','An unnamed hypothetical airship crash is proposed as an excuse; generic airship wording preserves the question.'),
(97332,'complete','Zeppelin'):('case_duplicate_generic_transport','zeppelin tower','The no-airship-tower joke is translated with its negation. No named ship or transport route is identified.'),
(97332,'complete','Captain'):('hypothetical_unnamed_ship_role',"the ship's captain",'This is a hypothetical unnamed ship captain in an excuse question. The role is translated; it is distinct from the actual Captain authority referenced in576.progress.')
}
rootFlags={(r['id'],r['field']):r['missingMaintainedEnglishMatches']for r in read(W/'maintained-identity-screen.json')['partitions']['stv_routes']};screen=[]
for q in ids:
 for f in ['title','detail','objective','progress','complete']:
  terms=rootFlags.get((q,f),[]);ds=[]
  for t in terms:
   decision,phrase,reason=D[(q,f,t)];assert phrase.casefold()in E[str(q)]['english'][f].casefold()
   ds.append({'term':t,'decision':decision,'reason':reason,'sourcePhrase':phrase})
  screen.append({'id':q,'field':f,'missingMaintainedEnglishMatches':terms,'englishSHA256':ts(E[str(q)]['english'][f]),'reviewedMyanmarSHA256':ts(M[str(q)][f]),'termDispositions':ds})
assert len(screen)==115 and sum(len(r['termDispositions'])for r in screen)==31 and sum(bool(r['termDispositions'])for r in screen)==20
notes={
595:'Scout cove north of Booty Bay along Savage Coast; southern Stranglethorn report, skeptical pirate voice, barrel/map/coins and both player tokens preserved. Progress absent.',
597:'Red X and standing position, camp secrecy, signal-before-attack and approaching-person condition retained. Objective reports to Crazz; no Progress invented.',
599:'Planned Bloodsail attack, Blackwater ownership, immediate report and suicidal Overlook Cliffs comparison preserved; same-title step remains distinct.',
604:'Infiltrate then raid then recover charts and written orders. Objective binds10 Swashbucklers, Charts3920 and Orders3921; southern camp report distinct.',
608:'Firallon scorn, fleet-versus-party contrast and assassination sequence retained. Three full target identities/ranks retained; attack-before-enemy and three cheers retained.',
587:'Sea-life pragmatism, grog/snuff vices, herbalist stock/shipment robbery, persuasion joke and just-before-departure thanks preserved; Snuff3910x15.',
576:'Old sailor\'s lost/enchanting eye story, sight perspective, actual Captain reference, keelhaul threat, crow\'s nest/bilge contrast and restored-sight exclamations preserved; item3897.',
586:'All five fields preserve speaking-head stage, rage/revenge, east direction, survive-then-chief condition, shattered armor, hostile curse and Nether rematch. Exact8/6/4 targets and armor3909.',
588:'Nezzliok speaks without invented head direction. Body/soul control, lack of player magic, doubtful Darkspear rescue and tiny surviving hope preserved; Progress absent.',
589:'Uncertain rescue, spirits consulted while gathering, southeast Crystalvein Mine, Ironjaw Basilisks, rare Pulsing Blue Shards3911x3 and final-ritual-after-Eye condition retained.',
591:'East Mosh\'Ogg Ogre Mound, Ogre Mage Mai\'Zoth, stronger-still conditional, only rescue hope and feared future spirit-realm reign preserved; item3616.',
592:'Mind\'s Eye, provided Soul Gem3912 and required Filled Soul Gem3913 remain distinct. Stun, head placement, soul capture, then Nimboya order preserved; locales and two-part purpose retained.',
593:'Actually inspected direct-heading Progress and its required Soul Gem3912 table; separate hidden Completion leaves mindless body. No detail/objective invented; side metadata discrepancy retained separately.',
598:'Bloodscalp trophies, southeast Skullsplitter tribe, ongoing conflict despite departure, conditional friendship and Basilisk/sapling comparison retained; necklaces3916x25.',
209:'Expensive tiger-fang export, horn substitutes, undetectable fraud and buyer-ignorance excuse preserved; monthly shipment, impatience, interrupted cleaning complaint and output/productivity preserved; tusks1524x18.',
606:'Gambling debt, last week, conceal animal origin, frightened response and Sea Wolf question retained. Full Shaky Phillipe/Sea Wolf MacKinley independent per field; Mistvale Giblets3919x5.',
607:'Debtor\'s intention/oath/drunkenness excuse and plea against violence retained. Provided3922, Shaky nickname/tremble/card-reading joke and reward direction preserved.',
609:'All three full debtors and valuable items retained; months overdue, curse/witching, northeast ruins, three-person metaphor and cannot-afford-to-lose warning preserved.',
613:'Full Maury identity and locked foot/key distinct. Northeast Mosh\'Ogg mound, excessive winnings chase, possible key possession and conditional many kills retained; Mackinley casing source-specific.',
97332:'Postrescue distrust, no other courier before Zimmix, narrator-height joke, package277974 and Whizzbuzz destination/Riverglades retained. Full Lozgil confirmed independently; paid threat, hypothetical excuses/no tower joke preserved.',
1127:'Only current title/detail/objective available. Repeat mixture4016x12 for reward5806 after1122; races not narrowed to car races; installed36/current35 reqlevel recorded independently.',
617:'Full objective hold required:10 Bundles conflicts with ten/10 stalks and item4029x10. Enabled fields preserve supported stalks, unknown use, north beach, business condition and livelihood voice; no neutralized objective.',
623:'Separate provided bundle4028x1, Alliance Theramore handoff after617. Week delay, willingness/wrong-crowd danger, blank gap, two class markers and dismissive docks ending retained; no UA-only inspection stage invented.'
}
review={'result':'CHANGES_REQUIRED','partition':'stv_routes','reviewer':'Fresh independent assisted reviewer; not author','questIDs':23,'fieldSlots':115,'sourcedFields':107,'enabledFields':106,'unavailableFields':8,'formalHeldFields':1,'translationResult':'PASS','machineIntegrityResult':'PASS','documentationResult':'CHANGES_REQUIRED','requiredTextCorrections':0,'requiredDocumentaryLeafCorrections':39,'quests':[{'id':q,'fieldsReviewed':['title','detail','objective','progress','complete'],'issues':[],'reviewNotes':notes[q],'fieldHashes':{f:{'englishSHA256':ts(E[str(q)]['english'][f]),'reviewedMyanmarSHA256':ts(M[str(q)][f])}for f in ['title','detail','objective','progress','complete']}}for q in ids],
'groupCheckpoints':[{'group':i+1,'questIDs':g,'fieldSlots':5*len(g),'allEnglishMyanmarFieldsActuallyRead':True,'primaryHTMLBoundariesAndTablesRead':True,'result':'PASS','requiredTextFindings':[]}for i,g in enumerate(groups)],
'evidenceIssues':C['evidenceIssues'],'maintainedIdentityScreenDispositions':screen,
'checks':{'actualScopedRootVerifier':{'result':'PASS','sourceFile':'verify_workers.py','sourceSHA256':C['validatorSourceSHA256'],'onlyModification':'Terminal WRITE redirected to independently owned receipt; all validation logic executed unchanged.','receipt':'stv_routes-review-raw.json','receiptSHA256':sha(O/'stv_routes-review-raw.json'),'sourceFields':107,'enabledFields':106},'actualOwnedSourceContracts':{'result':'PASS','sourceSHA256':C['sourceContractCheckerSHA256'],'onlyModification':'Terminal receipt WRITE redirected; all111 meaningful bad controls and validation logic executed unchanged.','receipt':'stv_routes-review-contracts.json','receiptSHA256':sha(O/'stv_routes-review-contracts.json'),'badControlsRejected':111},'independentSourceAndAliasChecks':{'result':'PASS','receipt':'stv_routes-review-checks.json','receiptSHA256':sha(O/'stv_routes-review-checks.json'),'allRawFieldsAccountedOnce':107,'all115CurrentAuditHashAliasesChecked':True,'all3CheckpointHashesChecked':True,'exactOwnIDAndType5Gatherer':23,'actualInstalledTypedQuestRecordsDecoded':23,'UAIndividualVariantsCompared':23,'allAvailableFieldsIndividuallyCompared':True,'maintained6468TermsUnchanged':True,'nativeProofreadingProven':False,'currentLiveProven':False}},
'frozenIntegrity':{'before':C['frozenBefore'],'after':C['frozenAfter'],'originalsUnchanged':True},'upstreamPins':read(W/'upstream-reference.json'),'metadataPins':read(W/'metadata-reference.json'),'formalHoldDisposition':{'id':617,'field':'objective','decision':'Keep full field disabled; do not neutralize or silently fix units.','englishSHA256':ts(E['617']['english']['objective']),'reviewedMyanmarSHA256':None,'rawDeepLProposalSHA256':read(P/'held-fields.json')[0]['rawDeepLSHA256'],'reason':read(P/'held-fields.json')[0]['reason']},
'sourceCaveats':['Secondary60.tools access returned403; actual saved current Wowhead English boundaries reviewed.','1127 current primary has no Progress/Completion; upstream-only text remains unavailable. Current reqlevel35 and installed36 are separate evidence, with no live eligibility claim.','593 direct-heading Progress includes required Soul Gem3912, while detail/objective are unavailable. Current Gatherer_side0 and installed Horde race mask are recorded separately.','588 UA head direction and623 UA inspection-bundle stage are absent from current English and are not invented.','617 bundles/stalks unit conflict remains a full objective hold;623 provided bundle4028 is a separate item from617 required reed4029.'],
'fullNameProof':{'actualInstalledTOCSHA256':C['actualInstalledTOCSHA256'],'NPC4631':C['actualNPC4631'],'prior97328HTMLSHA256':C['actualPrior97328HTMLSHA256'],'reviewed97332CompleteMyanmarSHA256':ts(M['97332']['complete']),'maintainedWholePhonetic':'ဝေါ့ဖ်မားစတာ လော့ဇ်ဂီလ်'},
'pronunciationOverrides':{},'annotationExceptionChanges':[],'onlineGlossary':'DeepL Free pro_required recorded by root; local6468-term maintained map applied editorially and unchanged.','pending':['Native Myanmar proofreading of23 quests and106 enabled fields.','Native approval of55 new full-name/item/place pronunciation proposals; consistency checks are not native approval.','Current live Forever dialogue/branch and source conflict verification, including617.objective.','Controller hardware verification.'],
'noCandidateCorrectionReviewYet':True,'scope':'Only assigned independent review JSON and unique stv_routes-review-* helpers/receipts written. Frozen author/shared/product/Git/state untouched.','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat()}
# Guard every documentary leaf again before delivery.
for item in review['evidenceIssues']:
 p=P/item['file'];assert sha(p)==item['authorFileSHA256'];leaf=read(p)
 for k in item['jsonPath']:leaf=leaf[k]
 assert leaf==item['oldValue']
for row in screen:assert [d['term']for d in row['termDispositions']]==row['missingMaintainedEnglishMatches']
(O/'stv_routes.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
# Freeze only this review's owned files, excluding this manifest itself.
owned=[p for p in O.iterdir()if p.is_file()and(p.name=='stv_routes.json'or p.name.startswith('stv_routes-review-'))and p.name!='stv_routes-review-manifest.json']
for p in owned:
 if p.suffix in ['.py','.json']:
  assert b'\r'not in p.read_bytes(),(p.name,'CR bytes')
  assert not any(line.rstrip()!=line for line in p.read_text(encoding='utf8').splitlines()),(p.name,'trailing whitespace')
manifest={'result':'PASS','partition':'stv_routes','reviewSHA256':sha(O/'stv_routes.json'),'sha256':{p.name:sha(p)for p in sorted(owned)},'excluded':['stv_routes-review-manifest.json (self)'],'frozenAuthorManifestSHA256':C['frozenBefore']['manifestSHA256'],'nativeLiveController':'pending; not inferred','frozenAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat()}
(O/'stv_routes-review-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
for f,h in manifest['sha256'].items():assert sha(O/f)==h
for f,h in read(P/'frozen-artifact-hashes.json')['sha256'].items():assert sha(P/f)==h
print(json.dumps({'result':review['result'],'questIDs':23,'fieldSlots':115,'sourcedFields':107,'enabledFields':106,'requiredTextCorrections':0,'documentaryLeafCorrections':39,'broadFlagFields':20,'individualTermDispositions':31,'reviewSHA256':sha(O/'stv_routes.json'),'reviewManifestSHA256':sha(O/'stv_routes-review-manifest.json'),'ownedFrozenFiles':len(owned),'authorFrozenFilesUnchanged':71},ensure_ascii=False))
