from pathlib import Path
import copy,datetime,hashlib,json,re,sys
from collections import Counter
P=Path.cwd();W=P/'work/afternoon-2026-12-04';R=P/'work/Myanmar-Forever-v1.2.29';F=W/'shaman-completion';O=W/'independent-review'
sys.path.insert(0,str(R/'tools'));import build_release as b
import fetch_quest_sources as fetch
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'));from linguistic_lint import lint
read=b.read;sha=b.sha;ts=b.text_sha
EXPECTED_MANIFEST='519848706e9b2ca49851c8e68c4a382558b11012ab39ac15af5d4a1227184412'
EXPECTED_EN='480558b69e052730319394a0ff59975c0d2ff9ca115c75f7d3d4ddb0da8ff5b5'
EXPECTED_MY='1c24cb060fc36233a36cd92b3432241643a4484a5759ce96deacd45faf2e4477'
IDS=[98517,97243,97244,97245,97257];FIELDS=['title','detail','objective','progress','complete']
assert sha(F/'frozen-artifact-hashes.json')==EXPECTED_MANIFEST
frozen=read(F/'frozen-artifact-hashes.json')['sha256'];assert len(frozen)==20
before={n:sha(F/n) for n in frozen};assert before==frozen
pack=read(F/'pack.json');sources=read(F/'english-sources.json');audit=read(F/'review-audit.json');edited=read(F/'edited.json');fetched=read(F/'sources/fetched.json');ctx=read(F/'context-review.json');prov=read(F/'comparison-provenance.json')
request=read(F/'deepl-request.json');response=read(F/'deepl-response.json');index=read(F/'deepl-index.json')
prior_manifest=read(R/'releases/1.2.28.json');old,oldrows,*_=b.compose(prior_manifest)
assert len(old)==len(oldrows)==2236 and sum(map(len,old.values()))==11180
assert old['98517']['complete'] is None

def scope_guard(pk):
 assert pk['rows']==[] and pk['drafts']=={},'Unexpected new record'
 assert set(pk['overrides'])=={'98517'},'Wrong quest ID'
 assert set(pk['overrides']['98517'])=={'complete'},'Wrong field'
 assert not pk.get('heldFields'),'Unexpected hold'

def provenance_guard(req,resp,idx):
 assert req.get('targetLangs')==['MY'],'Wrong target'
 assert not req.get('sourceLang'),'Source auto-detection changed'
 assert len(req['text'])==len(idx)==1,'Input/index cardinality mismatch'
 assert req['text'][0]==sources['98517']['english']['complete'],'Raw request does not match English'
 assert not resp.get('isError'),'DeepL returned error'
 sc=resp['structuredContent'];assert len(sc['translations'])==1,'Target cardinality mismatch'
 target=sc['translations'][0];assert target['targetLang']=='MY','Response target mismatch'
 assert len(target['translations'])==1,'Output cardinality mismatch'
 tr=target['translations'][0];assert tr['detectedSourceLanguage']=='EN','Wrong detected language'
 z=idx[0];assert (z['id'],z['field'],z['requestIndex'],z['responseIndex'],z['responseTargetIndex'])==(98517,'complete',0,0,0),'Wrong raw index'
 assert z['text']==req['text'][0] and z['englishSHA256']==ts(z['text'])==EXPECTED_EN,'Raw English hash/index mismatch'
 parsed=[]
 for c in resp['content']:
  if c.get('type')=='text':
   try: parsed.append(json.loads(c['text']))
   except (ValueError,TypeError):pass
 assert parsed==[sc],'Structured/raw response disagreement'
 assert ts(tr['text'])==prov['rawDeepLSHA256']==audit[0]['fields']['complete']['rawDeepLSHA256'],'Raw Myanmar hash mismatch'
 assert sc.get('ignoredParameters')==['context'],'Ignored context evidence changed'
 return tr['text']

scope_guard(pack);assert edited==pack['overrides']
raw=provenance_guard(request,response,index);en=sources['98517']['english']['complete'];my=pack['overrides']['98517']['complete']
assert ts(en)==EXPECTED_EN and ts(my)==EXPECTED_MY
for key,n in [('requestSHA256','deepl-request.json'),('responseSHA256','deepl-response.json'),('indexSHA256','deepl-index.json')]:assert prov[key]==sha(F/n)
assert prov['priorComposedValue'] is None
for key in ['myanmarSHA256','editedSHA256','readMyanmarSHA256']:assert audit[0]['fields']['complete'][key]==ts(my)
b.validate_fields('98517',pack['overrides']['98517'],sources['98517'],audit[0],set())
issues=lint(pack['overrides'],pack['pronunciations'],pack['annotationExceptions']);assert issues==[]
literal=lambda t:Counter(re.findall(r'<[^<>]+>',t or ''))
assert literal(en)==literal(my)==literal(raw)==Counter({'<name>':1})
assert not re.search(r'\d',my) and my.endswith('စကြမလား?') and '\n' not in en and '\n' not in my
# Compose the frozen pack through the real composer using virtual read-only inputs.
virtual=(R/'__independent_review_shaman__').resolve()
def composed(pk=pack,src=sources,ar=audit):
 original_read=b.read;original_sha=b.sha
 def virtual_read(p):
  p=Path(p)
  if p.parent.resolve()==virtual:return copy.deepcopy({'pack.json':pk,'english-sources.json':src,'review-audit.json':ar}[p.name])
  return original_read(p)
 def virtual_sha(p):
  if Path(p).parent.resolve()==virtual:return hashlib.sha256(json.dumps(pk,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
  return original_sha(p)
 manifest=copy.deepcopy(prior_manifest);manifest['packs'].append('__independent_review_shaman__')
 try:b.read=virtual_read;b.sha=virtual_sha;return b.compose(manifest)
 finally:b.read=original_read;b.sha=original_sha
new,newrows,*_=composed()
def conservation_guard(d,rows):
 assert rows==oldrows,'Prior rows/aliases changed'
 assert set(d)==set(old),'Prior quest set changed'
 changes=[(q,f) for q,fs in old.items() for f,t in fs.items() if d[q][f]!=t]
 assert changes==[('98517','complete')],('Unexpected old-field mutation',changes)
 assert d['98517']['complete']==my,'Final value changed'
 return changes
changes=conservation_guard(new,newrows)
negatives=[]
def reject(name,fn,expected):
 try:fn()
 except (AssertionError,KeyError,ValueError) as err:
  message=str(err);assert expected in message,(name,'Wrong rejection',message)
  negatives.append({'name':name,'result':'REJECTED','actualError':message})
 else:raise AssertionError((name,'Negative control was accepted'))
pk=copy.deepcopy(pack);pk['overrides']['98517']['complete']=my.replace('<name>','');ar=copy.deepcopy(audit);ar[0]['fields']['complete']['myanmarSHA256']=ts(pk['overrides']['98517']['complete'])
reject('removed literal name marker with refreshed translation hash',lambda:b.validate_fields('98517',pk['overrides']['98517'],sources['98517'],ar[0],set()),'Changed placeholder')
src=copy.deepcopy(sources);src['98517']['english']['complete']=en.replace('returned','departed')
reject('changed English text with stale English hash',lambda:b.validate_fields('98517',pack['overrides']['98517'],src['98517'],audit[0],set()),'English review stale')
ar=copy.deepcopy(audit);ar[0]['fields']['complete']['myanmarSHA256']='0'*64
reject('altered final translation audit hash',lambda:b.validate_fields('98517',pack['overrides']['98517'],sources['98517'],ar[0],set()),'Myanmar review stale')
pk=copy.deepcopy(pack);pk['overrides']={'97243':pk['overrides']['98517']}
reject('wrong quest ID despite same title',lambda:scope_guard(pk),'Wrong quest ID')
pk=copy.deepcopy(pack);pk['overrides']['98517']={'progress':my}
reject('wrong dialogue state',lambda:scope_guard(pk),'Wrong field')
pk=copy.deepcopy(pack);pk['overridePriorSHA256']={'98517':{'complete':'0'*64}}
reject('declared prior hash for null field through real composer',lambda:composed(pk),'Expected prior translation is missing')
src=copy.deepcopy(sources);src['98517']['english']['complete']=None;ar=copy.deepcopy(audit);ar[0]['fields']['complete']['englishSHA256']=None
reject('unavailable source with refreshed absent-source hash',lambda:b.validate_fields('98517',pack['overrides']['98517'],src['98517'],ar[0],set()),'Invented source state')
resp=copy.deepcopy(response);resp['structuredContent']['translations'][0]['translations'].append(copy.deepcopy(resp['structuredContent']['translations'][0]['translations'][0]))
reject('raw response output cardinality mismatch',lambda:provenance_guard(request,resp,index),'Output cardinality mismatch')
mut=copy.deepcopy(new);mut['97257']['objective']=mut['97257']['objective'].replace('အချိန်မကုန်ခင်','အချိန်ကုန်ပြီး')
assert mut['97257']['objective']!=new['97257']['objective']
reject('conservation rejects changed older timer instruction',lambda:conservation_guard(mut,newrows),'Unexpected old-field mutation')
mutrows=copy.deepcopy(newrows);mutrows[0]['en']='wrong title'
reject('conservation rejects changed prior row or alias',lambda:conservation_guard(new,mutrows),'Prior rows/aliases changed')
# Exact own-ID primary metadata, raw state boundaries and independently reparsed sources.
dec=json.JSONDecoder();metadata=read(W/'metadata.json');own_metadata=[];boundary_sections={};source_checks=[]
for q in IDS:
 qid=str(q);p=F/'sources'/f'{q}-wowhead.html';html=p.read_text(encoding='utf8');parsed=fetch.parse_wowhead(html);ref=fetched[qid]['references']['wowhead']
 assert parsed==ref['english'] and sha(p)==ref['sha256']
 own=[dec.raw_decode(html[m.end():])[0] for m in re.finditer(r'\$\.extend\(g_quests\['+qid+r'\],\s*',html)];assert own and all(z==own[0] for z in own)
 gather=[]
 for m in re.finditer(r'WH\.Gatherer\.addData\(\s*5\s*,\s*\d+\s*,\s*',html):
  z=dec.raw_decode(html[m.end():])[0]
  if qid in z:gather.append(z[qid])
 assert gather and all(z==gather[0] for z in gather)
 o=own[0];g=gather[0];s=metadata[qid]['S'];assert o['id']==q and o['name']==g['name_enus']==parsed['title']=='Call of Fire'
 assert o['reqlevel']==s['4']==10 and o['level']==s['5']==10 and g['reqclass']==s['7']==64 and o['side']==g['_side']==2
 own_metadata.append({'id':q,'ownQuest':o,'ownGatherer':g,'installedRecord':metadata[qid]})
 clean=re.sub(r'<script\b[^>]*>.*?</script>','',html,flags=re.S|re.I);start=clean.index('<h2 class="heading-size-3">Description</h2>');end=re.search(r'<h2[^>]*>(?:Gains|Rewards)</h2>',clean[start:]).start()+start
 boundary_sections[qid]=clean[start:end]
 source_checks.append({'id':q,'HTMLSHA256':sha(p),'reparsedEqualsFrozenEnglish':True,'ownIDConfirmed':True,'availableFields':[f for f in FIELDS if parsed.get(f)]})
 if q==98517:
  assert parsed['progress'] is None
  marker=re.search(r'<div id="lknlksndgg-completion"[^>]*>(.*?)</div>',html,re.S);assert marker and fetch.clean(marker[1])==en
  assert 'Description</h2>' in boundary_sections[qid] and 'Completion</a></h2>' in boundary_sections[qid]
# Check prior English and all old Myanmar independently of the author's context claims.
prior_sources={}
for rel in prior_manifest['packs']:
 for q,src in read(R/rel/'english-sources.json').items():
  if int(q) in IDS:prior_sources[q]=src
slot_reviews=[]
notes={
(98517,'title'):'Ordinary title is translated semantically and matches all same-title stages.',
(98517,'detail'):'Young Skyborne greeting, spirit approval, declined mentorship and return to elemental home/mentors preserved.',
(98517,'objective'):'Either named mentor on Zephras, Shaman training and Mulgore skycutter northwest of Thunder Bluff preserved.',
(98517,'progress'):'Unavailable in primary HTML; remains null.',
(98517,'complete'):'New fill: pleasure, return to plural us, this important rite, literal name and invitation question preserved; informal mentor register agrees with old chain.',
(97243,'title'):'Same title identified by exact own ID, distinct from opening handoff.',
(97243,'detail'):'Four elements, listening condition, Windshapers/Olariaan identity and western shrine directions preserved; capitalization correction needs no Myanmar change.',
(97243,'objective'):'Torch delivery, recipient and shrine/lowland location preserved.',
(97243,'progress'):'Acknowledgment and question about carried object preserved, including name.',
(97243,'complete'):'Torch brought, young class, offer to teach and hard realm preserved; cannot be confused with new opening completion.',
(97244,'title'):'Same title retained for heart stage; no stage reassignment.',
(97244,'detail'):'Former loyalty, betrayal, blood, northeast farm/south shrine, kill and heart instructions with gruesome necessity preserved.',
(97244,'objective'):'Faladiel target and named heart item in Gustberry preserved.',
(97244,'progress'):'Betrayer heart as potent reagent, willing flames and intensified burning preserved.',
(97244,'complete'):'Blood creed, painful reminder, pleased speaker and further task preserved; inserted be merely repairs current English grammar.',
(97245,'title'):'Same title retained for mask stage; no reassignment.',
(97245,'detail'):'Kuramaa/stump/hill/pylon, knock, win combat, wooden mask, resistance and only flame warning preserved.',
(97245,'objective'):'Locate home, defeat spirit and bring mask to Olariaan after victory preserved.',
(97245,'progress'):'Eternal spirit returns when needed, its powerful mask and ritual value preserved; current Its fixes English possessive already reflected in Myanmar.',
(97245,'complete'):'Materials obtained, light eternal flame and commune with spirits preserved.',
(97257,'title'):'Same title retained for timed ritual finale.',
(97257,'detail'):'Speaker places materials, summons spirits, conditional acceptance, capture on torch, carry to Valanaar brazier quickly and dissipating Firelands flames preserved.',
(97257,'objective'):'Wait for Olariaan at Brazier of Offering, follow instructions and deliver Eternal Flame before timer expires preserved.',
(97257,'progress'):'Praise and Windshaper honor preserved, including name.',
(97257,'complete'):'Flame burning again, trial complete, pleased Fire Totem gift, use well, respect/consumption warning and communal way preserved.'}
assert len(ctx['contextsActuallyRead'])==25
for c in ctx['contextsActuallyRead']:
 q=c['id'];qid=str(q);f=c['field'];current=fetched[qid]['references']['wowhead']['english'][f]
 assert c['english']==current and c['currentMyanmar']==old[qid][f] and c['priorMyanmarSHA256']==ts(old[qid][f])
 final=new[qid][f];assert final==(my if (q,f)==(98517,'complete') else old[qid][f])
 slot_reviews.append({'id':q,'field':f,'englishSHA256':ts(current),'priorEnglishSHA256':ts(prior_sources[qid]['english'].get(f)),'priorMyanmarSHA256':ts(old[qid][f]),'readMyanmarSHA256':ts(final),'result':'PASS','review':notes[(q,f)]})
assert {(v['id'],v['field']) for v in slot_reviews}=={(q,f) for q in IDS for f in FIELDS}
# Pin and catalog integrity are separate from meaning/live status.
up=read(W/'upstream-reference.json');mr=read(W/'metadata-reference.json');assert sha(W/'metadata.json')==mr['decodedCatalogSHA256']==mr['decodedInstalledRecordsSHA256'];assert sha(W/'summary-metadata.json')==mr['summaryMetadataSHA256']
terms=read(W/'maintained-pronunciations.json');assert len(terms)==5482
assert sha(P/'work/upstream/1.1.4/UA_Forever/entries/forever/cliend_db/quests.lua')==up['catalogSHA256']
upstream_zip=[]
for z in (P/'work/upstream').glob('UA_Forever-1.1.4.zip'):
 if sha(z)==up['assetSHA256']:upstream_zip.append(str(z))
assert upstream_zip,'Pinned upstream package not found'
after={n:sha(F/n) for n in frozen};assert after==before==frozen
receipt={'result':'PASS','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'frozenManifestSHA256':EXPECTED_MANIFEST,'frozenFilesBefore':before,'frozenFilesAfter':after,'scriptSHA256':sha(Path(__file__)), 'executionHistory':[{'result':'initial harness run failed before any report output','reason':'Review script searched version subfolder for upstream ZIP; actual pinned ZIP is in work/upstream. Owned script path corrected; candidate inputs unchanged.'}], 'commands':[{'command':'work/venv/Scripts/python.exe -B -X utf8 work/afternoon-2026-12-04/independent-review/shaman-completion-review-checks.py','result':'PASS','tests':['real validate_fields partial override','linguistic_lint only override','literal marker Counter','actual JSON request/content/structured/index provenance and file/text SHA','real 1.2.28 composer with frozen override as virtual read-only pack','all 2236 records/11180 slot conservation','independently parsed primary/source boundaries and exact own-ID metadata','installed metadata and upstream catalog/package hash checks'] }],'positiveChecks':{'newRecords':0,'existingFieldsFilled':1,'priorQuestCount':2236,'priorFieldSlots':11180,'otherPriorSlotsPreserved':11179,'rowAliasesPreserved':True,'onlyChangedField':changes,'linguisticLintIssues':issues,'inputTexts':1,'outputTargets':1,'outputTexts':1,'rawIndexRecords':1,'literalMarkers':dict(literal(my))},'negativeControls':negatives,'sourceChecks':source_checks,'ownIDMetadata':own_metadata,'primaryDialogueBoundarySections':boundary_sections,'upstreamPackagePathsVerified':upstream_zip}
receipt_path=O/'shaman-completion-review-checks.json';receipt_path.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
report={'result':'PASS','reviewer':'fresh independent assisted reviewer /root/af4_shaman_review; did not author proposed text','reviewedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':{'newRecords':0,'existingFields':1,'field':'98517.complete','groupIDs':IDS,'fieldSlotsActuallyRead':25,'enabledMyanmarFieldsRead':24,'unavailableProgressSlotsRead':1},'sourceAssistedSemanticReview':'PASS','independentAssistedReview':'PASS','nativeMyanmarProofreading':'pending','newPronunciationReview':'not applicable to new field: no new identity or pronunciation; existing spellings remain assisted editorial proposals pending native review','currentLiveVerification':'not tested','controllerHardwareVerification':'not tested','runtimeFontAndZIPValidation':'pending root actual final build and NPC pipeline; no live, font-render or package claim from this review','sourcePins':{'upstream':up,'latestOfficialCountercheck':{'URL':'https://github.com/sysrover/UA_Forever/releases/latest','observedRelease':'1.1.4','observedShortCommit':'bbc2f57','result':'Agrees with pinned release; browser-retrieved official release page on this review turn.'},'installedQuestieDB':mr,'maintainedTermCount':len(terms),'maintainedTermsSHA256':sha(W/'maintained-pronunciations.json'),'basePublishedVersion':'1.2.28','basePublishedCommit':'5983c8f1ce0ff0f6960e1110166492a6ed9c4911','baseManifestSHA256':sha(R/'releases/1.2.28.json')},'englishSHA256':ts(en),'finalMyanmarSHA256':ts(my),'rawDeepLSHA256':ts(raw),'rawProvenance':{'requestFileSHA256':sha(F/'deepl-request.json'),'responseFileSHA256':sha(F/'deepl-response.json'),'indexFileSHA256':sha(F/'deepl-index.json'),'requestIndex':0,'responseIndex':0,'responseTargetIndex':0,'sourceDetected':'EN','target':'MY','inputCount':1,'outputCount':1,'context':'Supplied genuine surrounding English; DeepL Free explicitly ignored context. No claim it affected translation.','rawToEditedReview':'Raw courtesy/formal first person was adjusted to existing mentor register. Returned to plural us, important rite, pleasure and invitation question retained; no identity, quantity or lore added.'},'frozenManifestSHA256':EXPECTED_MANIFEST,'frozenFileCount':len(frozen),'frozenFilesBefore':before,'frozenFilesAfter':after,'candidateInputSHA256':{n:sha(F/n) for n in ['pack.json','edited.json','english-sources.json','review-audit.json','context-review.json','comparison-provenance.json','sources/fetched.json']},'priorNullAndConservation':receipt['positiveChecks'],'sourceBoundaryDecision':'98517 has a real Completion disclosure/div after Description and before Gains, with the exact English text. No Progress section is present. This opening handoff completion differs from 97243 torch-return completion. The failed 60.tools SSL fetch is unavailable evidence, not an inspected absent state.','sourceDiscrepancies':[{'id':98517,'issue':'Current objective paragraph break differs from prior whitespace only.','decision':'Meaning and older Myanmar preserved.'},{'id':97243,'issue':'Current Skywall capitalization.','decision':'Identity already correctly retained in older Myanmar; unchanged.'},{'id':97244,'issue':'Current single space in detail and added be in needs to be done.','decision':'Whitespace/grammar corrections only; older Myanmar already conveys intended task.'},{'id':97245,'issue':'Current Its replaces erroneous It\'s in progress.','decision':'Older Myanmar already conveys possessive mask; unchanged.'}],'metadataDecisions':[{'ids':IDS,'decision':'Exact own-ID name/title, required level10, quest level10, class64 and Horde side2 checked. Source metadata is not live pickup verification.'},{'id':98517,'issue':'Current primary starts3066/3173/3344 and ends252382/254082; installed record starts3173/3344, end252382.','decision':'Record static metadata scope difference. Existing English/Myanmar either-mentor objective agrees with current source; fill invents no receiver identity and runtime receiver mapping is unchanged.'},{'ids':[97243,97244,97245,97257],'issue':'Current Gatherer reqrace0 versus installed masks8589934592 or8589934770; primary g_quests omits race/class on these later steps, Gatherer reqclass64.','decision':'Do not expand race eligibility or claim live pickup. Preserve old metadata/runtime; no new translated eligibility statement is enabled.'}],'slotReviews':slot_reviews,'commandsAndNegativeControls':{'receiptFile':receipt_path.name,'receiptSHA256':sha(receipt_path),'negativeControlCount':len(negatives),'negativeControls':negatives},'requiredCorrections':[],'unresolvedEnabledFieldIssues':[],'approvalLimit':'PASS is independent assisted source/meaning and machine integrity review for the frozen single-field candidate. Author-stage independent pending labels remain historical and unchanged. Root integration, actual runtime/font/ZIP validation and publication are later gates.'}
report_path=O/'shaman-completion.json';report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
assert {n:sha(F/n) for n in frozen}==frozen
print(json.dumps({'result':'PASS','reportPath':str(report_path),'reportSHA256':sha(report_path),'receiptSHA256':sha(receipt_path),'frozenFiles':len(frozen),'contextSlots':len(slot_reviews),'newRecords':0,'existingFields':1,'negativeControlsRejected':len(negatives),'pending':['native Myanmar proofreading','current live verification','controller hardware verification','root final runtime/font/ZIP build']},ensure_ascii=False))