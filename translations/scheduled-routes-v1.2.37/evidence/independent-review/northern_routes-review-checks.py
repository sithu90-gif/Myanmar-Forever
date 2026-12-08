from pathlib import Path
import json,sys,re,hashlib,datetime,ast,copy,html,urllib.request
BASE=Path.cwd();W=BASE/'work/afternoon-2026-12-08';P=W/'northern_routes';O=W/'independent-review';R=BASE/'work/Myanmar-Forever-v1.2.37'
rd=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ts=lambda s:hashlib.sha256(s.encode()).hexdigest() if s is not None else None
write=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
manifest=P/'frozen-artifact-hashes.json';assert sha(manifest)=='c513132edefad896bac65c599ed6e9b7c1db0b2088d6df48eef485db665ffa07'
frozen=rd(manifest)['sha256'];before={n:sha(P/n) for n in frozen};assert before==frozen and len(before)==51
s=rd(P/'english-sources.json');d=rd(P/'edited.json');a={str(x['id']):x for x in rd(P/'review-audit.json')};prov=rd(P/'comparison-provenance.json');seed=rd(W/'maintained-pronunciations.json');pron=rd(P/'pronunciations.json');selection=rd(W/'selection.json');ids=[str(x['id']) for x in selection['groups']['northern_routes']];fields=['title','detail','objective','progress','complete'];assert len(ids)==12
# Execute the ACTUAL scoped validator. Replace its terminal destination only.
v=W/'verify_workers.py';original=v.read_text(encoding='utf8');old="(W/filename if len(groups)==3 else W/groups[0]/filename).write_text";new="(W/'independent-review/northern_routes-review-raw.json').write_text";assert original.count(old)==1
transformed=original.replace(old,new);assert transformed.replace(new,old)==original
priorargv=sys.argv;sys.argv=[str(v),'northern_routes'];exec(compile(transformed,str(v),'exec'),{'__file__':str(v),'__name__':'__main__'});sys.argv=priorargv
sys.path.insert(0,str(R/'tools'));import build_release as b
from fetch_quest_sources import parse_wowhead
rawreceipt=rd(O/'northern_routes-review-raw.json');assert rawreceipt['result']=='PASS' and rawreceipt['sourcedFields']==rawreceipt['enabledFields']==56
# Independently re-extract exact own-ID records, type5 Gatherer records and state boundaries.
root=rd(W/'current-primary-own-id-metadata.json')['records'];installed=rd(W/'metadata.json');facts=rd(P/'own-id-source-metadata.json');sanity=rd(P/'source-sanity.json');boundary=rd(P/'source-boundaries.json');semnotes=rd(P/'semantic-notes.json');dec=json.JSONDecoder();sourcechecks=[];aliases=[];slotchecks=[];seen=set()
for q in ids:
 raw=(P/(q+'-wowhead.html')).read_text(encoding='utf8');assert sha(P/(q+'-wowhead.html'))==s[q]['sourceHTMLSHA256']
 own=[dec.raw_decode(raw[m.end():])[0] for m in re.finditer(r'\$\.extend\(g_quests\['+q+r'\],\s*',raw)];assert own and all(x==own[0] for x in own)
 gathers=[]
 for m in re.finditer(r'WH\.Gatherer\.addData\(\s*5\s*,\s*16\s*,\s*',raw):
  table=dec.raw_decode(raw[m.end():])[0]
  if q in table:gathers.append(table[q])
 assert gathers and all(x==gathers[0] for x in gathers)
 o=own[0];g=gathers[0];ins=installed[q];assert o['id']==int(q) and o['name']==s[q]['en']==g['name_enus'] and o['side']==g['_side'] and g['reqclass']==g['reqrace']==0
 assert root[q]['ownQuest']==o==facts[q]['ownQuest']==sanity[q]['ownQuest']
 assert root[q]['ownGatherer']==g==facts[q]['ownType5Gatherer16'][0]==sanity[q]['ownType5Gatherer16']
 assert ins==facts[q]['installedRecord'] and ins['S']==root[q]['installedSummary']
 assert (o['reqlevel'],o['level'])==(ins['S']['4'],ins['S']['5'])
 side=o['side'];race=ins['S'].get('6');assert (side==1 and race==4294967373) or (side==2 and race==8589934770) or (side==3 and race is None)
 primary=parse_wowhead(raw);assert primary==s[q]['english']==s[q]['references']['wowhead']['english']
 assert '403' in s[q]['references']['sixty']['error'] and not (P/(q+'-sixty.html')).exists()
 desc=re.search(r'<h2[^>]*>Description</h2>',raw).start();prefix=raw[raw.index('<h1'):desc];plain=re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',re.sub(r'<script\b.*?</script>','',prefix,flags=re.S)))).strip()
 tables=sanity[q]['checkedTableLabelsAndCounts']
 for t in tables:assert re.search(re.escape(t['label'])+r'\s*\(\s*'+str(t['count'])+r'\s*\)',plain),(q,t)
 assert [[t['label'],t['count']] for t in tables]==semnotes[q]['sourceDisplayTableCounts']
 ua=facts[q]['UAvariants'];sel=next(x for x in selection['groups']['northern_routes'] if str(x['id'])==q);assert ua==sel['uaVariants'] and all(v['en']==o['name'] for v in ua)
 hasprogress=bool(re.search(r'>Progress</a></h2>',raw));assert hasprogress==bool(primary['progress'])==boundary[q]['progressHeadingPresent']
 hascomplete=bool(re.search(r'>Completion</a></h2>',raw));assert hascomplete==bool(primary['complete'])==boundary[q]['completionHeadingPresent']
 aliases.append({'id':int(q),'primaryTitle':o['name'],'UAEnglishAliases':[v['en'] for v in ua],'UAStates':[[f for f in fields if v.get(f)] for v in ua],'currentSide':side,'installedRaceMask':race,'currentClassMask':g['reqclass'],'currentRaceMask':g['reqrace']})
 for f in fields:
  en=s[q]['english'][f];my=d[q][f];rr=a[q]['fields'][f];pv=prov['fields'][q][f]
  assert rr['englishSHA256']==pv['englishSHA256']==semnotes[q]['englishFieldHashes'][f]==ts(en)
  for alias in ['myanmarSHA256','editedSHA256','finalEditedSHA256']:assert rr[alias]==ts(my)
  for alias in ['editedSHA256','finalEditedSHA256','myanmarSHA256']:
   if alias in pv:assert pv[alias]==ts(my)
  if en is None:
   assert my is None and pv['rawDeepLSHA256'] is None
  else:
   assert len(en.split('\n\n'))==len(my.split('\n\n'))
   assert sorted(re.findall(r'<(?:name|class|race)>',en))==sorted(re.findall(r'<(?:name|class|race)>',my))
   assert sorted(re.findall(r'\d+',en))==sorted(re.findall(r'\d+',my))
   rq=rd(P/pv['rawDeepLRequestFile']);rsp=rd(P/pv['rawDeepLResponseFile']);ix=rd(P/pv['rawDeepLIndexFile']);i=pv['requestIndex'];oi=pv['responseIndex'];ti=pv['responseTargetIndex']
   assert 'sourceLang' not in rq and rq['targetLangs']==['MY'] and rq.get('context')
   assert not rsp['isError'] and rq['text'][i]==ix[i]['text']==en and str(ix[i]['id'])==q and ix[i]['field']==f
   rawtext=rsp['structuredContent']['translations'][ti]['translations'][oi]['text'];assert ts(rawtext)==pv['rawDeepLSHA256'];pair=(pv['rawDeepLRequestFile'],i);assert pair not in seen;seen.add(pair)
  slotchecks.append({'id':int(q),'field':f,'englishSHA256':ts(en),'reviewedMyanmarSHA256':ts(my),'state':'available' if en else 'unavailable; null reviewed','allCurrentHashAliases':'PASS'})
 sourcechecks.append({'id':int(q),'ownQuestCopies':len(own),'ownType5Gatherer16Copies':len(gathers),'sourceHTMLSHA256':sha(P/(q+'-wowhead.html')),'requiredLevel':o['reqlevel'],'questLevel':o['level'],'side':side,'typedInstalledRecord':'PASS','objectiveTables':tables,'progressHeading':hasprogress,'completionHeading':hascomplete,'paragraphMarkersDigits':'PASS'})
assert len(seen)==56 and len(slotchecks)==60
for batch in prov['batchFiles']:
 for k in ['request','response','index']:assert sha(P/batch[k+'File'])==batch[k+'SHA256']
allpairs={(p.name,i) for p in P.glob('deepl-*-request.json') for i in range(len(rd(p)['text']))};assert allpairs==seen
# Whole retained-name pronunciations across all displayed fields, independently selected from source reread.
identities={
'2418':{'detail':['Shadowforge Dwarves','Uldaman','Angor Fortress'],'objective':['Dentrium Power Stones',"An'Alleum Power Stones",'Badlands','Rigglefuzz']},
'707':{'title':['Prospector Ironband'],'detail':['Loch Modan','Prospector Ironband'],'objective':["Ironband's Excavation Site",'Loch Modan','Prospector Ironband'],'complete':['Prospector Stormpike']},
'704':{'title':['Agmond'],'detail':['Agmond','Uldaman','troggs'],'objective':['Carved Stone Urns','Loch Modan','Prospector Ironband'],'progress':['troggs'],'complete':['troggs','Prospectors','Agmond']},
'2398':{'title':['Dwarves'],'detail':['Uldaman','Ironforge','Dwarves','troggs','Baelog'],'objective':['Uldaman','Baelog'],'complete':['Olaf']},
'2240':{'detail':["Chamber of Khaz'mul",'Ironforge',"Explorers' League",'Prospector Stormpike'],'objective':["Baelog's Journal",'Prospector Stormpike'],'complete':["Chamber of Khaz'mul",'Baelog','Uldaman','Ironforge']},
'1360':{'detail':['Badlands','Uldaman','troggs','North Common Hall'],'objective':['Uldaman','North Common Hall','Krom Stoutarm','Ironforge'],'progress':['troggs'],'complete':['Dwarves','Stoutarm']},
'2342':{'detail':['Garrett','Uldaman','South Common Hall'],'objective':['Uldaman','South Common Hall','Patrick Garrett','Undercity'],'complete':['Garrett']},
'507':{'title':['Lord Aliden Perenolde'],'detail':['Lord Aliden Perenolde','Lordamere Lake','Warchief'],'objective':['Lord Aliden Perenolde','Elysa','Taretha']},
'543':{'title':['Perenolde Tiara'],'detail':['Perenolde Tiara','Alterac','Perenolde','Ironforge',"Grel'borg the Miser",'Ogre Mage','Ruins of Alterac'],'objective':['Perenolde Tiara','Stormwind','Remington Ridgewell']},
'212':{'detail':['Chilled Basilisk in Lime Vinaigrette','Cold Eye Basilisk','Chilled Basilisk Haunch','Stranglethorn'],'objective':['Cold Eye Basilisk','Chilled Basilisk Haunch','Blue Recluse','Angus Stern']},
'1048':{'title':['Scarlet Monastery'],'detail':['Dark Lady','Lich King','Scarlet Crusade','Human','Tirisfal Glades','Scarlet Monastery','High Inquisitor Whitemane'],'objective':['High Inquisitor Whitemane','Scarlet Commander Mograine','Herod, the Scarlet Champion','Houndmaster Loksey','Undercity','Varimathras'],'progress':['High Inquisitor Whitemane','Scarlet Commander Mograine','Herod, the Scarlet Champion','Houndmaster Loksey'],'complete':['Dark Lady','Forsaken']},
'2932':{'detail':['Witherbark trolls','Horde','Thrall','Hinterlands','Forsaken','Tarren Mill',"Hiri'watha","Zun'watha"],'objective':['Witherbark Skulls',"Nimboya's Pike","Nimboya's Laden Pike",'Hinterlands','Witherbark','Stranglethorn','Nimboya'],'complete':['Witherbark']}}
def checkident(values):
 for q,fs in identities.items():
  for f,terms in fs.items():
   for t in terms:assert t+' ('+pron[t]+')' in values[q][f],(q,f,t,'whole pronunciation missing')
checkident(d)
for term,value in seed.items():assert pron[term]==value
proposed=rd(P/'new-pronunciation-proposals.json')['terms'];assert set(pron)==set(seed)|set(proposed) and len(proposed)==29
for t,ann in proposed.items():assert pron[t]==ann
assert pron['Lord Aliden Perenolde']==seed['lord']+' '+seed['Aliden Perenolde']
assert pron['Herod, the Scarlet Champion']==seed['Herod the Scarlet Champion']
assert pron["Ironband's Excavation Site"].startswith(seed["Ironband's Excavation"]+' ')
for t in ['Chilled Basilisk in Lime Vinaigrette','Cold Eye Basilisk','Chilled Basilisk Haunch']:assert seed['basilisk'] in pron[t]
# Execute the exact author's source-bound contract checker and all original negative controls, without any author writes.
code=(P/'finish_evidence.py').read_text();start=code.index('def check(values):');stop=code.index('# Both power-stone');block=code[start:stop]
i=rd(P/'identity-contracts.json');sem=rd(P/'semantic-contracts.json')
for c in i['contracts']:
 en=s[str(c['id'])]['english'][c['field']];assert c['englishSHA256']==ts(en) and all(t.casefold() in en.casefold() for t in c['englishTerms'])
for key,h in sem['englishSHA256'].items():q,f=key.split('.');assert h==ts(s[q]['english'][f])
ns={'i':i,'s':sem,'d':d,'e':s,'copy':copy,'re':re};exec(compile(block,str(P/'finish_evidence.py')+':checker-only','exec'),ns);authorneg=ns['negative'];assert len(authorneg)==47 and all(x['result']=='rejected' for x in authorneg)
# Independent bad controls target whole names in each field and source-specific semantics.
extra=[]
def reject(name,q,f,fn,checker):
 bad=copy.deepcopy(d);bad[q][f]=fn(bad[q][f]);assert bad[q][f]!=d[q][f]
 try:checker(bad)
 except (AssertionError,TypeError,ValueError):extra.append({'case':name,'id':int(q),'field':f,'result':'rejected'});return
 raise AssertionError('Accepted independent bad control '+name)
for q,fs in identities.items():
 for f,terms in fs.items():
  t=terms[0];reject('Remove whole first identity '+q+'.'+f,q,f,lambda text,t=t:text.replace(t,'UNRELATED_ENTITY',1),checkident)
# Source phrase constraints, chosen from bilingual reread; no test implies native certification.
conditions=[('1360','detail','North Common Hall','North Common Hall'),('2342','detail','South Common Hall','South Common Hall'),('507','complete','မရည်ရွယ်ခဲ့ပါဘူး','မရည်ရွယ်ခဲ့ပါဘူး'),('212','objective','မလွှတ်ရပါ','မလွှတ်ရပါ'),('1048','detail','<class>','<class>'),('2932','objective','ထံ ပြန်လာပါ','ထံ ပြန်လာပါ')]
def checkextra(values):
 checkident(values)
 for q,f,needle,_ in conditions:assert needle in values[q][f],(q,f,needle)
 assert '20' not in values['2932']['objective'] and '20' not in values['2932']['detail']
 assert values['1360']['objective']!=values['2342']['objective']
checkextra(d)
for q,f,needle,_ in conditions:reject('Remove source condition '+q+'.'+f,q,f,lambda text,n=needle:text.replace(n,'REMOVED_SOURCE_CONDITION',1),checkextra)
reject('Invent table-only20 in 2932 narrative','2932','objective',lambda text:'20 '+text,checkextra)
reject('Swap northern same-title objective to Horde story','1360','objective',lambda text:d['2342']['objective'],checkextra)
# Root broad screen: independently dispose every term, including lower/upper-case aliases.
disp={
(212,'detail','basilisks'):('Cold Eye Basilisks','equivalent plural identity','Cold Eye Basilisk is fully retained and annotated; Myanmar plural marker carries the repeated plural target.'),
(212,'detail','Keep'):('keep fresh','ordinary verb','The meat freshness condition is semantic Myanmar; no named Keep is referenced.'),
(212,'detail','king'):("a king's feast",'ordinary metaphor','The speaker owes a royal feast; no named King identity or rank-holder occurs.'),
(543,'detail','Master'):('master jewelers','ordinary skill adjective','The craftsmanship claim describes skilled jewelers and names no Master NPC.'),
(704,'detail','Ancient'):('ancient urns','ordinary age adjective','Quoted ancient describes the urns; it is not an Ancient creature or a named item label.'),
(704,'complete','Well'):('Well done!','ordinary praise','The greeting is praise, with no named well.'),
(704,'complete','Ancient'):('ancient artifacts','ordinary age adjective','The age of artifacts is translated semantically; Ancient is not an identity here.'),
(707,'detail','Excavation Site'):('his excavation site','generic possessive site description','The source offer names Prospector Ironband and Loch Modan; his excavation site is a descriptive phrase. The independently displayed objective retains the full named site.'),
(1048,'detail','The Dark Lady'):('the Dark Lady','identity retained without article','Dark Lady and its exact maintained pronunciation appear in this field; the English article carries no separate identity.'),
(1048,'progress','Well'):('as well','ordinary additive phrase','The additional top-brass kill order is retained; well is not a place.'),
(1048,'complete','Well'):('served the Dark Lady well','ordinary adverb','The quality of service is conveyed with ကောင်းကောင်း.'),
(1048,'complete','The Dark Lady'):('the Dark Lady','identity retained without article','The whole Dark Lady identity is independently annotated in completion.'),
(1360,'detail','Excavation Site'):('Uldaman excavation site','generic site description','Uldaman and Badlands are retained and annotated; excavation site describes Uldaman rather than naming another place.'),
(1360,'progress','Well'):('Well now','ordinary discourse marker','The opening question uses ကဲ; no named well is involved.'),
(1360,'complete','Hand'):('in hand','ordinary body part','The stein is physically held in a hand; no faction or item named Hand is present.'),
(2240,'detail','Hand'):('task at hand','ordinary idiom','The current task is rendered as လုပ်ရမယ့် အလုပ်; no Hand identity is intended.'),
(2342,'detail','Infernal'):('these infernal bats','ordinary curse adjective','The speaker insults the bats; these are not Infernal demons. The abusive tone and bat identity remain.'),
(2342,'complete','Well'):('bloody well worth','ordinary intensifier','The payment-value emphasis is rendered semantically; no well identity occurs.'),
(2398,'detail','Dwarven'):('dwarven might','equivalent race adjective','The field retains Dwarves with its whole maintained annotation, then refers to their strength.'),
(2398,'complete','Well'):('Well here you are','ordinary discourse marker','ကဲ introduces the arrival and beard-wager consequence; no named well.'),
(2418,'complete','Keep'):('keep going, and going, and going','ordinary verb','The threefold continuing-power joke is preserved without inventing a Keep building.')}
rootscreen=rd(W/'maintained-identity-screen.json')['partitions']['northern_routes'];assert len(rootscreen)==17
flagmap={(r['id'],r['field']):r['missingMaintainedEnglishMatches'] for r in rootscreen};dispositions=[]
for q in ids:
 for f in fields:
  terms=flagmap.get((int(q),f),[]);row={'id':int(q),'field':f,'missingMaintainedEnglishMatches':terms,'englishSHA256':ts(s[q]['english'][f]),'reviewedMyanmarSHA256':ts(d[q][f]),'termDispositions':[]}
  for term in terms:
   norm={'King':'king','infernal':'Infernal','dwarven':'Dwarven'}.get(term,term);phrase,decision,reason=disp[(int(q),f,norm)];assert phrase in s[q]['english'][f]
   row['termDispositions'].append({'term':term,'decision':decision,'reason':reason,'sourcePhrase':phrase})
  dispositions.append(row)
assert len(dispositions)==60 and sum(bool(x['missingMaintainedEnglishMatches']) for x in dispositions)==17
# Supplemental source checks for high-risk quest structure.
assert installed['507']['13']==[506] and installed['507']['S']['22']==508
assert [x[0] for x in installed['1048']['10'][0]]==[3977,3976,3975,3974]
assert installed['2932']['S']['11']==15002 and installed['2932']['21']==[9320]
assert s['1360']['en']==s['2342']['en'] and root['1360']['ownQuest']['side']==1 and root['2342']['ownQuest']['side']==2
assert {int(q) for q in ids if s[q]['english']['progress'] is None}=={707,2398,2240,2932}
assert facts['2240']['UAvariants'][0]['progress'] and sanity['2240']['UAConflictsOrDifferences']==[]
# Independently refresh the official pin through uncached API. Tool browser cache was stale; this direct API is authoritative.
def api(path):
 rq=urllib.request.Request('https://api.github.com/repos/sysrover/UA_Forever/'+path,headers={'User-Agent':'MyanmarForever-independent-review','Cache-Control':'no-cache'});return json.load(urllib.request.urlopen(rq,timeout=25))
latest=api('releases/latest');upstream=rd(W/'upstream-reference.json');assert latest['tag_name']==upstream['version'] and latest['published_at']==upstream['publishedAtUTC']
commit=api('commits/'+latest['tag_name'])['sha'];assert commit==upstream['commit']
after={n:sha(P/n) for n in frozen};assert after==before==frozen and sha(manifest)=='c513132edefad896bac65c599ed6e9b7c1db0b2088d6df48eef485db665ffa07'
receipt={'result':'PASS','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'partition':'northern_routes','frozenManifestSHA256':sha(manifest),'all51FrozenHashesBefore':before,'all51FrozenHashesAfter':after,'validator':{'path':str(v),'originalSHA256':sha(v),'transformedSHA256':ts(transformed),'onlyChange':'Terminal write destination redirected to independent-review/northern_routes-review-raw.json; complete validation logic unchanged','receiptSHA256':sha(O/'northern_routes-review-raw.json')},'sourceChecks':sourcechecks,'all60SlotHashes':slotchecks,'rawDeepLCalls':3,'rawDeepLAvailableFieldChains':len(seen),'allActualRequestFieldsAccountedExactlyOnce':True,'allUAEnglishAliasesAndStateMatrices':aliases,'maintainedMapTermsUnmodified':len(seed),'newPronunciationProposals':len(proposed),'wholeFieldIdentityChecks':sum(len(fs) for fs in identities.values()),'wholeIdentityAnnotationsChecked':sum(len(t) for fs in identities.values() for t in fs.values()),'authorSourceContractControls':authorneg,'independentNegativeControls':extra,'maintainedIdentityScreenDispositions':dispositions,'freshOfficialUpstream':{'checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'version':latest['tag_name'],'publishedAtUTC':latest['published_at'],'commit':commit,'releaseURL':latest['html_url'],'packageSHA256':upstream['assetSHA256'],'catalogSHA256':upstream['catalogSHA256'],'packageCatalogDisposition':'Batch pins recorded; independent reviewer refreshed official version/commit. Root release process owns physical package/catalog rehash.'},'nativeMyanmarProofreading':'pending','newPronunciationNativeApproval':'pending','currentLiveVerification':'not tested','controllerHardwareVerification':'not tested'}
write(O/'northern_routes-review-checks.json',receipt)
print(json.dumps({'result':'PASS','frozenFiles':len(after),'fieldSlots':len(slotchecks),'rawDeepLFields':len(seen),'authorNegativeControls':len(authorneg),'independentNegativeControls':len(extra),'rootFlaggedRows':len(rootscreen),'rootIndividualTermDispositions':sum(len(x['termDispositions']) for x in dispositions),'checkReceiptSHA256':sha(O/'northern_routes-review-checks.json')},ensure_ascii=False))
