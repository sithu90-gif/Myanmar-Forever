from pathlib import Path
import json,re,sys,hashlib,runpy,copy,datetime,io,contextlib
P=Path('C:/Users/edwar/Documents/Codex/2026-11-05/what-is-our-latest-wow-addon');W=P/'work/morning-2026-12-05';D=W/'dustwallow_routes';R=P/'work/Myanmar-Forever-v1.2.30';O=W/'independent-review'
sys.path[:0]=[str(R/'tools'),str(R/'Myanmar_Forever_NorthshireTest/BuildSource')]
import build_release as b
from fetch_quest_sources import parse_wowhead,clean,fields as fetchfields
from audit_coverage import load_ua,compare_upstream
from linguistic_lint import lint,occurrences
read=b.read;sha=b.sha;th=b.text_sha;F=['title','detail','objective','progress','complete']
manifest=read(D/'frozen-artifact-hashes.json');manifestHash=sha(D/'frozen-artifact-hashes.json')
assert manifestHash=='e31250c5e887c2e21023413dda5b36a4216d1736d98680374e83525bbd8f3c00'
def frozen():
 assert len(manifest['sha256'])==82
 for name,h in manifest['sha256'].items():assert sha(D/name)==h,('frozen changed',name)
 return {n:sha(D/n) for n in manifest['sha256']}
before=frozen();start=datetime.datetime.now(datetime.timezone.utc).isoformat()
e=read(D/'english-sources.json');m=read(D/'edited.json');bound=read(D/'source-boundaries.json');reviews={str(x['id']):x for x in read(D/'review-audit.json')};prov=read(D/'comparison-provenance.json');selection=read(W/'selection.json');rows=selection['groups']['dustwallow_routes'];metadata=read(W/'metadata.json');globalmeta=read(W/'current-primary-own-id-metadata.json')['records'];pins=read(W/'upstream-reference.json');metapin=read(W/'metadata-reference.json');maint=read(W/'maintained-pronunciations.json');pron=read(D/'pronunciations.json');ex=read(D/'annotation-exceptions.json');hold=read(D/'held-fields.json');holdset={(str(x['id']),x['field']) for x in hold}
assert len(maint)==5594 and len(metadata)==6098 and metapin['version']=='1.1.10'
assert sha(W/'metadata.json')==metapin['decodedCatalogSHA256']==sha(W/'installed-records.json')
cat=P/'work/upstream/1.2.1/UA_Forever/entries/forever/cliend_db/quests.lua';zipfile=P/'work/upstream/UA_Forever-1.2.1.zip'
assert sha(cat)==pins['catalogSHA256'] and sha(zipfile)==pins['assetSHA256']
assert pins['version']=='1.2.1' and pins['commit']=='27557a5e2f7aafe077ce7b72928d4a0ac6e9142f'
ua,_=load_ua(cat);old,_=load_ua(P/'work/upstream/1.1.4/UA_Forever/entries/forever/cliend_db/quests.lua');upchanges=compare_upstream(old,ua)
assert set(e)==set(m)=={str(x['id']) for x in rows}
assert selection['reviewGroups']['dustwallow_routes']==[[1218,1206,1203,1201,1202,1219,1220],[1238,1239,1240,1261,1262,7541],[1259,1285,1286,1287,1222,1271,1270]]
assert holdset=={('1222','detail'),('1270','detail')}
# Execute the exact scoped root verifier. Intercept only its final report write.
rootScript=W/'verify_workers.py';expected=D/'raw-source-proof-audit-dustwallow_routes.json';rawReceipt=O/'dustwallow_routes-review-raw.json';originalWrite=Path.write_text;writes=[]
def reviewwrite(path,data,*a,**kw):
 assert path.resolve()==expected.resolve(),('unexpected mutation',str(path))
 writes.append(str(path));return originalWrite(rawReceipt,data,*a,**kw)
savedArgv=sys.argv[:];sys.argv=[str(rootScript),'dustwallow_routes'];Path.write_text=reviewwrite
try:
 with contextlib.redirect_stdout(io.StringIO()) as stdout:runpy.run_path(str(rootScript),run_name='__main__')
 rootstdout=stdout.getvalue()
finally:Path.write_text=originalWrite;sys.argv=savedArgv
raw=read(rawReceipt);assert raw['result']=='PASS' and raw['sourcedFields']==89 and raw['enabledFields']==87 and len(writes)==1
# Real author checks execute in their documented no-write mode, preserving all checks and controls.
authorScript=D/'check_owned.py';sys.argv=[str(authorScript),'--check-only']
try:
 with contextlib.redirect_stdout(io.StringIO()) as out:runpy.run_path(str(authorScript),run_name='__main__')
 authorstdout=out.getvalue();authorResult=json.loads(authorstdout.strip().splitlines()[-1])
finally:sys.argv=savedArgv
assert authorResult['negativeControlsRejected']==19
contracts=runpy.run_path(str(authorScript),run_name='independent_review_import')['check_contracts'];contracts(m)
# Exact raw own-ID metadata, independent secondary reparse, state boundaries, all linked identities.
dec=json.JSONDecoder();sourceChecks=[];fieldHashes={};annotationReview=[]
for selected in rows:
 q=str(selected['id']);path=D/(q+'-wowhead.html');html=path.read_text(encoding='utf8');primary=parse_wowhead(html)
 own=[dec.raw_decode(html[x.end():])[0] for x in re.finditer(r'\$\.extend\(g_quests\['+q+r'\],\s*',html)]
 gather=[]
 for x in re.finditer(r'WH\.Gatherer\.addData\(\s*5\s*,\s*16\s*,\s*',html):
  table=dec.raw_decode(html[x.end():])[0]
  if q in table:gather.append(table[q])
 assert own and all(z==own[0] for z in own) and gather and all(z==gather[0] for z in gather)
 assert own[0]==bound[q]['ownQuest']==globalmeta[q]['ownQuest']
 assert gather==bound[q]['ownGatherer'] and gather[0]==globalmeta[q]['ownGatherer']
 assert own[0]['id']==int(q) and own[0]['name']==primary['title']==e[q]['english']['title']
 assert gather[0]['name_enus']==primary['title'] and gather[0]['_side']==own[0]['side']
 assert gather[0]['reqclass']==0 and gather[0]['reqrace']==0
 assert selected['installedRecord']==metadata[q]==bound[q]['installedRecord']
 assert selected['metadata']==metadata[q]['S']==globalmeta[q]['installedSummary']
 assert own[0]['level']==metadata[q]['S']['5'] and own[0]['reqlevel']==metadata[q]['S']['4']
 assert not re.search(r'<NYI>|REUSE ME|\bUnused\b',primary['title'],re.I)
 assert selected['uaVariants']==ua[int(q)]==bound[q]['UAVariants']
 assert bound[q]['UAEnglishAliases']==[x['en'] for x in ua[int(q)]]
 assert primary['title'].casefold() in {x['en'].casefold() for x in ua[int(q)]}
 refs=e[q]['references'];secondary=None
 for refname,ref in refs.items():
  if 'error' in ref:
   assert q=='1240' and refname=='sixty' and not (D/(q+'-sixty.html')).exists();continue
  src=D/(q+'-'+refname+'.html');assert sha(src)==ref['sha256']
  if refname=='wowhead':assert ref['english']==primary;continue
  rawsecondary=src.read_text(encoding='utf8');patterns={'title':r'<h1[^>]*>(.*?)</h1>','objective':r'<article[^>]*>\s*<p class="preserve-lines">(.*?)</p>'}
  patterns.update({f:rf'<h2>{h}</h2>\s*<p class="preserve-lines">(.*?)</p>' for f,h in fetchfields.items()})
  secondary={f:clean(match[1]) or None if (match:=re.search(pattern,rawsecondary,re.S)) else None for f,pattern in patterns.items()};assert secondary==ref['english']
 headings=[clean(x) for x in re.findall(r'<h2\b[^>]*>(.*?)</h2>',html,re.S)]
 links=[]
 for a in re.finditer(r'<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>',html,re.S):
  name=clean(a[2])
  if name and not name.startswith('http') and re.search(r'(?:item|npc|object|faction|spell)(?:=|%3D)\d+',a[1],re.I):
   link={'name':name,'url':a[1]}
   if link not in links:links.append(link)
 assert links==bound[q]['linkedHTMLIdentities']
 h1=re.search(r'<h1[^>]*class="heading-size-1"[^>]*>',html);table=html[h1.start():html.find('<h2',h1.end())]
 sourceChecks.append({'id':int(q),'ownQuest':own[0],'ownGatherer':gather,'UAEnglishAliases':bound[q]['UAEnglishAliases'],'UAVariantCount':len(ua[int(q)]),'sourceHTMLSHA256':sha(path),'objectiveTableText':clean(table),'objectiveTableSHA256':th(table),'stateHeadings':[x for x in headings if x in ['Description','Progress','Completion']],'secondaryReparse':'PASS' if secondary else '1240 recorded SSL timeout; all primary fields available','currentLiveEligibility':'not tested; exact current database record eligible for source review'})
 for f in F:
  en=e[q]['english'][f];my=m[q][f];r=reviews[q]['fields'][f]
  assert r['englishSHA256']==th(en)
  assert all(r[k]==th(my) for k in ['myanmarSHA256','editedSHA256','finalEditedSHA256'])
  assert prov['fields'][q][f]['englishSHA256']==th(en) and prov['fields'][q][f]['editedSHA256']==th(my)
  if en!=primary[f]:
   assert q=='1222' and f=='progress' and primary[f] is None and 'Progress' not in headings
   ov=e[q]['fieldSourceOverrides'][f];assert ov['reference']=='sixty' and secondary[f]==en and e[q]['references']['sixty']['sha256']==sha(D/'1222-sixty.html')
  if my is not None:
   assert len(my.split('\n\n'))==len(en.split('\n\n'))
   assert re.findall(r'<[^>]+>',my)==re.findall(r'<[^>]+>',en)
   assert sorted(re.findall(r'\d+',my))==sorted(re.findall(r'\d+',en))
  fieldHashes[q+'.'+f]={'englishSHA256':th(en),'reviewedMyanmarSHA256':th(my),'readEnglishMyanmarOrExplicitAbsence':True,'status':'formal held' if (q,f) in holdset else 'unavailable' if en is None else 'reviewed enabled'}
  annotated=[{'term':x['term'],'phonetic':x['annotation']} for x in occurrences(my or '') if x['annotation']]
  annotationReview.append({'id':int(q),'field':f,'englishSHA256':th(en),'reviewedMyanmarSHA256':th(my),'annotatedIdentities':annotated,'shortReferenceExceptions':ex.get(q,{}).get(f,{})})
assert not lint(m,pron,ex)
for term,value in pron.items():
 if term in maint:
  canonical=maint[term];canonical=canonical.get('pronunciation') if isinstance(canonical,dict) else canonical
  assert canonical==value,(term,canonical,value)
# Supplement independent semantic bad controls: written amounts, roles, uncertainty, lore and field-local pronunciation.
controls=[]
def reject(label,q,f,old,new):
 bad=copy.deepcopy(m);assert old in bad[q][f];bad[q][f]=bad[q][f].replace(old,new,1)
 try:contracts(bad)
 except AssertionError:controls.append({'label':label,'id':int(q),'field':f,'result':'rejected'})
 else:raise AssertionError(('independent bad control accepted',label))
reject('two spies reduced to one','1202','detail','သူလျှိုနှစ်ယောက်ကို','သူလျှိုတစ်ယောက်ကို')
reject('one escaped spy changed to two','1202','detail','သူလျှိုတစ်ယောက် နောက်ပိုင်း','သူလျှိုနှစ်ယောက် နောက်ပိုင်း')
reject('marines changed to generic navy','1285','detail','ရေတပ်ခြေလျင်တပ်','ရေတပ်')
reject('equipment records omitted','1259','detail','အသုံးအဆောင်ပစ္စည်းတွေအထိ','လူအင်အားအထိ')
reject('Alliance escort destination changed to Horde destination','1222','objective','Morgan Stern','Mebok Mizzyrix')
reject('Horde escort destination changed to Alliance destination','1270','objective','Mebok Mizzyrix','Morgan Stern')
reject('conditional question made possession assertion','1240','progress','မင်းအနားမှာ','မင်းထဲမှာ')
reject('recorded uncertainty made final certainty','1238','complete','ဖြစ်သွားနိုင်တယ်','ဖြစ်သွားပြီ')
bad=copy.deepcopy(m);bad['1220']['objective']=bad['1220']['objective'].replace(' (ကက်ပ်တင် ဂဲရန် ဗိုင်းမ်ဇ်)','');assert lint(bad,pron,ex);controls.append({'label':'field-local full ranked identity pronunciation removed','id':1220,'field':'objective','result':'rejected by actual linguistic lint'})
# Disposition every exact row and every term in the independent root broad screen.
screenPath=W/'maintained-identity-screen.json';screen=read(screenPath);assert sha(screenPath)=='3e5c5628e015149e3b2f9cbd29b583ebc5107604a7ebdc8803a17afda1446ff8'
reasons={
 '1218.detail':{'Cooking':'Ordinary repeated cooking activity, not profession-menu identity; ဟင်းချက် preserves the activity.','cooking':'Ordinary repeated cooking activity, not profession-menu identity; ဟင်းချက် preserves the activity.'},
 '1206.complete':{'Keep':'The verb in keep you company is companionship, retained as မင်းအဖော် ရတာပေါ့; no fortress identity.','chicken':'Ordinary food taste, ကြက်သား; neither a named creature target nor item link in this dialogue.'},
 '1203.detail':{'Blacksmith':'An unspecified craftsperson who may make the sword, rendered ပန်းပဲဆရာ; no named profession-menu identity.','Keep':'The verb in will not keep forever describes spoilage, retained as အထားမခံဘူး; no fortress identity.'},
 '1202.complete':{'Mission':'Ordinary mission/task of document recovery, ဒီတာဝန်; no named quest/item organization.'},
 '1219.detail':{'Hand':'Severed Orc body part, ဖြတ်ထားတဲ့ လက်, not a named Hand item; linked loose dirt is separately retained.'},
 '1219.complete':{'Well':'Adverb modifying reading Orcish ability, သိပ်မဖတ်တတ်ပေမယ့်; not an identity.'},
 '1220.detail':{'Barracks':'Unnamed barracks as a functional structure, စစ်တန်းလျား; named Theramore Isle retained and annotated independently.'},
 '1238.detail':{'Hand':'Severed Orc body part, ဖြတ်ထားတဲ့ လက်, not a named Hand item; linked loose dirt is separately retained.'},
 '1239.complete':{'Hands':'Idiom at the hands of the Alliance denotes culpability, Alliance ရဲ့ လက်ချက် ဟုတ်မဟုတ်; no named item or faction.'},
 '1240.complete':{'Well':'Discourse opening Well rendered ကဲ; no named well/location.'},
 '1261.detail':{'Mission':'Ordinary assigned espionage task, ငါ့တာဝန်; no named identity.'},
 '1262.detail':{'Hands':'Custody idiom in the hands of common soldiers, သာမန်စစ်သားတွေရဲ့ လက်ထဲမှာ; no named Hands identity.','Well':'Adverb in well schooled in Alliance politics, နှံ့စပ်တယ်; no named well.'},
 '1287.detail':{'Brutes':'Insult mindless brutes refers back to annotated ogres, ဉာဏ်မဲ့ လူကြမ်းကောင်တွေ; not an exact creature-name identity.'},
 '1271.complete':{'Hands':'Ordinary player body parts in wash your hands, လက်ဆေးလိုက်; no item identity.','Well':'Discourse marker introducing Stern family solidarity; no named well or object.'}}
dispositions=[]
for x in screen['partitions']['dustwallow_routes']:
 q=str(x['id']);f=x['field'];key=q+'.'+f;assert set(reasons[key])==set(x['missingMaintainedEnglishMatches'])
 dispositions.append(dict(x,englishSHA256=th(e[q]['english'][f]),reviewedMyanmarSHA256=th(m[q][f]),termDispositions=[{'term':t,'disposition':'ordinary source use; semantic Myanmar retained','reason':reasons[key][t]} for t in x['missingMaintainedEnglishMatches']]))
assert len(dispositions)==14
notes={1218:'Cooking patter, spice/life joke, stew sharing and 3 spices preserved; identifying item title retained.',1206:'Two eyes versus many spider eyes, 40 intact eyes, west cave, reverse naming question, staring eyes eaten last and chicken joke preserved.',1203:'Linked moonsteel broadsword identity preserved; generic swing blade translated, uncertain town/blacksmith route and spoilage urgency retained.',1201:'Uneasy truce, covert hostility, east of village, kill 9 before return and uncompromising Horde military voice retained.',1202:'Two spies sent, one escaped, papers thrown at sea, footlocker below docks, both player markers and secure information logic retained.',1219:'Loose dirt object identity, severed hand/tube/parchment nesting, uncertain importance and limited Orcish reading retained; Alliance evidence controls eligibility.',1220:'Full Captain names per field, better Orcish, Horde spies and northeastern Theramore Isle barracks retained.',1238:'Distinct Horde report wording, weeks spying and clear destination preserved; latest may be last and death feared remain uncertain.',1239:'Male Orc severed head, ragged wound, frozen snarl, defiant eyes; possible weapon/beast and whether Alliance culpable remain questions.',1240:'Troll magic/witchdoctor identities and full locations preserved; conditional spirit-speaking and spirit near player, not possession; brother address unchanged.',1261:'Ghost contradiction, expensive pendant, theft at night, muckshell kill ON RETURN journey, recovery and uncertain effects preserved.',1262:'Noble pendant, possible disguise OR theft, true owner, Alliance politics and Orc/human contrast retained.',7541:'Reward-only source fields remain null except title/completion; scholars need time, small token and service/honor retained.',1259:'Full ranked NPCs and guard organization, personnel AND equipment records, quick book search, distinct missing progress verified.',1285:'Reddon/Redpath record search, Lady Proudmoore crossing, Kul Tiras marines at sixteen, missing record, Vimes certainty/sarcasm and Daelin/Alliance lore retained.',1286:'Several defensive towers, abandoned Lost Point tower southeast OF INN, uncertain difficult questioning, hostile Jacken reply; separate Deserters step.',1287:'Reethe insistence on raiding, too few for ogres, repeated boundary crossing, left to self and request forget meeting; Caldwell duties and feasible search preserved.',1222:'Held offer and refined proposal read; exact secondary Progress absent in primary; escort Ignatz then Morgan/Theramore, uncle and future Blue Recluse feast preserved.',1271:'Reward-only source; nephew/associate research, Stern family solidarity, friends, wash hands then player honor party retained.',1270:'Held primary and secondary offers read; potion/money/indifference retained in held proposal; Horde escort to Mebok/Ratchet, encounter-conditional gift before southward return preserved.'}
quests=[]
for q in e:
 quests.append({'id':int(q),'fieldsReviewed':F,'issues':[],'notes':notes[int(q)],'fields':{f:fieldHashes[q+'.'+f] for f in F}})
after=frozen();assert before==after
report={'result':'PASS','partition':'dustwallow_routes','questIDs':20,'fieldSlots':100,'sourceAvailableFields':89,'enabledFields':87,'unavailableSlots':11,'formalHolds':[[1222,'detail'],[1270,'detail']],'genuineDeepLTexts':91,'additionalHeldVariants':2,'quests':quests,'evidenceIssues':[],'pronunciationOverrides':{},'annotationExceptionAdditions':[],'annotationExceptionRemovals':[],'maintainedIdentityScreenDispositions':dispositions,'maintainedIdentityScreenSHA256':sha(screenPath),'checks':{'actualRootVerifier':'PASS','actualRootVerifierSHA256':sha(rootScript),'actualRootVerifierOutput':rootstdout.strip(),'rootVerifierFinalWriteRedirectedTo':rawReceipt.name,'rootVerifierReceiptSHA256':sha(rawReceipt),'rawRequestResponseIndexHashAccounting':'91 actual request texts accounted once: 89 canonical fields plus 2 held secondary variants','actualAuthorCheckNoWriteMode':'PASS','actualAuthorCheckOutput':authorResult,'additionalIndependentNegativeControls':controls,'linguisticLint':'PASS','validate_fields':'PASS via actual scoped verifier','canonicalReviewAndProvenanceHashAliases':'100 slot English/Myanmar/current final aliases verified','primaryReparse':'20 exact own-ID pages','secondaryReparse':'19 saved pages; 1240 actual SSL timeout','metadata':'20 own g_quests and type5/16 Gatherer records; exact IDs, names, levels, required levels, side, race/class; separately matched installed records and root metadata','paragraphsMarkersDigits':'all 87 enabled fields preserve counts/paragraphs/exact source markers','identityRead':'full English/Myanmar all 100 slots and 2 held edited primary proposals; all current UA variants and English aliases; item/NPC/object links and objective tables; whole field-local annotations and narrow short references reviewed'},'sourceChecks':sourceChecks,'perFieldIdentityReview':annotationReview,'sourcePins':pins,'metadataPin':metapin,'maintainedPronunciationCount':len(maint),'newAssistedPronunciations':{t:v for t,v in pron.items() if t not in maint},'selectedUAChangesSince1_1_4':[x for x in upchanges['changedQuestRecords'] if str(x['id']) in e],'sourceCaveats':['1222.progress primary absent; exact separate secondary Progress heading and UA corroboration, saved reference/hash override.','1240 secondary actual SSL timeout; primary all five fields available.','1219/1220/1287 current primary ownQuest/Gatherer and installed records Alliance, UA faction Both broader; no faction expansion.','1222.detail and1270.detail preserve unsupported buddy/lady branch in evidence; no current live resolution or runtime expansion.'],'frozenIntegrity':{'result':'PASS','manifestSHA256':manifestHash,'all82BeforeAndAfter':True,'sha256Before':before,'sha256After':after},'fileSHA256':{n:sha(D/n) for n in ['english-sources.json','edited.json','review-audit.json','comparison-provenance.json','held-fields.json','annotation-exceptions.json','pronunciations.json','source-boundaries.json','source-sanity.json','semantic-notes.json','identity-contracts.json','semantic-contracts.json','maintained-identity-screen.json','author-summary.json']},'reviewScriptSHA256':sha(Path(__file__)),'startedAtUTC':start,'completedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'nativeMyanmarProofreading':'pending; this is independent assisted English/Myanmar review','newPronunciationApproval':'pending native review','currentLiveVerification':'not tested','controllerHardwareVerification':'not tested','scope':'Frozen author partition only. No author, candidate, product, Git, shared state or shared reports changed; root owns inherited holds/runtime/integration/package validation.'}
out=O/'dustwallow_routes.json';out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps({'result':report['result'],'questIDs':20,'fieldSlots':100,'genuineDeepLTexts':91,'independentBadControlsRejected':len(controls),'requiredIssues':0,'evidenceIssues':0,'report':str(out),'reportSHA256':sha(out),'rawReceiptSHA256':sha(rawReceipt),'frozen82Unchanged':True},ensure_ascii=False))