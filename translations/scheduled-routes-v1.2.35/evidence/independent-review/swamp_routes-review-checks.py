from pathlib import Path
import json,hashlib,re,sys,html,datetime,copy
P=Path.cwd();W=P/'work/afternoon-2026-12-07';F=W/'swamp_routes';O=W/'independent-review';R=P/'work/Myanmar-Forever-v1.2.35'
rd=lambda p:json.loads(p.read_text(encoding='utf-8'))
sh=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
th=lambda t:hashlib.sha256(t.encode('utf-8')).hexdigest() if t is not None else None
wr=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
manifestHash='b776f1835932d9e2c2c308969e81f30ddfb50dcf7b58439119d8e32a9a9b7e58'
def frozen():
 assert sh(F/'frozen-artifact-hashes.json')==manifestHash
 m=rd(F/'frozen-artifact-hashes.json')['sha256']
 assert all(sh(F/n)==h for n,h in m.items())
 assert {p.name for p in F.iterdir() if p.is_file()}==set(m)|{'frozen-artifact-hashes.json'}
 return {'result':'PASS','ownedArtifacts':len(m),'manifestSHA256':manifestHash,'allSHA256':m}
before=frozen()
# Actual root validator: retain every validation statement and redirect only its terminal write expression.
p=W/'verify_workers.py';s=p.read_text(encoding='utf8');old='(W/filename if len(groups)==3 else W/groups[0]/filename)';new="(W/'independent-review/swamp_routes-review-raw.json')";assert s.count(old)==1
sys.argv=[str(p),'swamp_routes'];exec(compile(s.replace(old,new),str(p),'exec'),{'__file__':str(p),'__name__':'__main__'})
# Actual frozen author contract validator, again changing only the receipt write target.
p=F/'check-owned-contracts.py';s=p.read_text(encoding='utf8');old="(D/'semantic-check-receipt.json')";new="(D.parent/'independent-review/swamp_routes-review-semantic.json')";assert s.count(old)==1
exec(compile(s.replace(old,new),str(p),'exec'),{'__file__':str(p),'__name__':'__main__'})
sys.path.insert(0,str(R/'tools'));from fetch_quest_sources import parse_wowhead
from audit_coverage import load_ua
sel=rd(W/'selection.json');src=rd(F/'english-sources.json');edited=rd(F/'edited.json');facts=rd(F/'source-facts.json');bound=rd(F/'source-boundaries.json');sanity=rd(F/'source-sanity.json');ownRoot=rd(W/'current-primary-own-id-metadata.json')['records'];metadata=rd(W/'metadata.json');installed=rd(W/'installed-records.json');au={str(x['id']):x for x in rd(F/'review-audit.json')};prov=rd(F/'comparison-provenance.json')['fields'];notes=rd(F/'semantic-notes.json');upstream=rd(W/'upstream-reference.json');pins=rd(F/'source-pins.json');dec=json.JSONDecoder()
assert pins['upstream']==upstream and pins['metadata']==rd(W/'metadata-reference.json')
assert pins['selectionSHA256']==sh(W/'selection.json') and pins['maintainedPronunciationsSHA256']==sh(W/'maintained-pronunciations.json')
uaPath=P/'work/upstream/1.2.1/UA_Forever/entries/forever/cliend_db/quests.lua';assert sh(uaPath)==upstream['catalogSHA256'];ua,_=load_ua(uaPath)
assert rd(W/'fresh-release.json')['tag_name']==upstream['version'];assert rd(W/'fresh-release.json')['assets'][0]['digest']=='sha256:'+upstream['assetSHA256'];assert rd(W/'fresh-remote-pins.json')['upstreamCommit']==upstream['commit']
expected=[str(x['id']) for x in sel['groups']['swamp_routes']];assert set(expected)==set(src)==set(edited)==set(facts);questReceipts=[];absent=[];allParagraphs=0;allHashAliases=0;uaStates=0
for q in expected:
 raw=(F/(q+'-wowhead.html')).read_text(encoding='utf8');parsed=parse_wowhead(raw);assert parsed==src[q]['english']==facts[q]['english']
 own=[dec.raw_decode(raw[m.end():])[0] for m in re.finditer(r'\$\.extend\(g_quests\['+q+r'\],\s*',raw)];assert own and all(v==own[0] for v in own)
 gather=[];item={};npc={};objects={}
 for ty,target in [(5,None),(3,item),(1,npc),(2,objects)]:
  for m in re.finditer(r'WH\.Gatherer\.addData\(\s*'+str(ty)+r'\s*,\s*\d+\s*,\s*',raw):
   data=dec.raw_decode(raw[m.end():])[0]
   if ty==5 and q in data:gather.append(data[q])
   elif target is not None:target.update(data)
 assert gather and all(v==gather[0] for v in gather)
 assert own[0]==facts[q]['ownQuest']==ownRoot[q]['ownQuest'];assert gather[0]==facts[q]['ownGatherer']==ownRoot[q]['ownGatherer'];assert ownRoot[q]['sourceHTMLSHA256']==sh(F/(q+'-wowhead.html'))
 assert own[0]['id']==int(q) and own[0]['name']==parsed['title'];assert not re.search(r'This quest is no longer available',raw,re.I);assert not re.search(r'<NYI>|REUSE ME|\bUnused\b',own[0]['name'],re.I)
 assert gather[0]['reqclass']==0 and gather[0]['reqrace']==0 and gather[0]['_side']==own[0]['side'];assert metadata[q]==facts[q]['installedRecord'];assert own[0]['level']==metadata[q]['S']['5'] and own[0]['reqlevel']==metadata[q]['S']['4']
 row=next(x for x in sel['groups']['swamp_routes'] if str(x['id'])==q);assert row['installedRecord']==metadata[q] and row['metadata']==metadata[q]['S'];assert ua[int(q)]==facts[q]['uaVariants']==row['uaVariants']
 tables=re.findall(r'<table[^>]*class="icon-list[^>]*>.*?</table>',raw,re.S);tt=[html.unescape(re.sub('<[^>]+>',' ',x)).strip() for x in tables];assert tt==bound[q]['objectiveTables']==sanity[q]['objectiveTables']
 s11=metadata[q]['S'].get('11')
 if s11:assert item[str(s11)]['name_enus']==bound[q]['S11CurrentItemLabel']==sanity[q]['providedCurrentLabel'] and any(item[str(s11)]['name_enus'] in t for t in tt)
 for f,en in parsed.items():
  text=edited[q][f]
  for k in ['englishSHA256']:assert au[q]['fields'][f][k]==th(en)
  for k in ['myanmarSHA256','editedSHA256','finalEditedSHA256']:assert au[q]['fields'][f][k]==th(text);allHashAliases+=1
  assert prov[q][f]['englishSHA256']==th(en) and prov[q][f]['editedSHA256']==th(text)
  assert notes[q]['englishFieldHashes'][f]==th(en) and notes[q]['currentEditedFieldHashes'][f]==th(text)
  assert bound[q]['fiveStateReview'][f]['currentEnglishSHA256']==th(en)
  assert bound[q]['fiveStateReview'][f]['uaAvailable']==[bool(v.get(f)) for v in ua[int(q)]]
  uaStates+=sum(bool(v.get(f)) for v in ua[int(q)])
  if en is None:assert text is None;absent.append(q+'.'+f)
  else:
   assert en.count('\n\n')==text.count('\n\n');allParagraphs+=1
   for marker in ['<name>','<class>','<race>']:assert en.count(marker)==text.count(marker)
 questReceipts.append({'id':int(q),'currentOwnID':own[0],'type5Gatherer':gather[0],'metadataS':metadata[q]['S'],'prerequisiteGroup12':metadata[q].get('12'),'prerequisiteSingle13':metadata[q].get('13'),'installedObjective8':metadata[q].get('8'),'installedStage9':metadata[q].get('9'),'installedObjectiveBindings10':metadata[q].get('10'),'sourceTables':tt,'S11':s11,'allUAEnglishAliases':[v['en'] for v in ua[int(q)]],'allUAFieldAvailability':{f:[bool(v.get(f)) for v in ua[int(q)]] for f in parsed},'primaryHTMLSHA256':sh(F/(q+'-wowhead.html')),'secondaryStates':src[q]['references'].get('sixty')})
maint=rd(W/'maintained-pronunciations.json');pn=rd(F/'pronunciations.json');assert all(v==maint[k] for k,v in pn.items() if k in maint)
assert edited['93663']['complete'].startswith('<Magtoor (မက်ဂ်ထူးရ်)')
# Raw proof completeness and genuine response envelope checks beyond the production validator.
rawcalls=[]
for b in rd(F/'comparison-provenance.json')['batchFiles']:
 rq=rd(F/b['requestFile']);response=rd(F/b['responseFile']);payload=response.get('structuredContent',response);ix=rd(F/b['indexFile'])['fields'];trs=payload['translations'][0]['translations']
 assert len(rq['text'])==len(trs)==len(ix);assert payload['translations'][0]['targetLang']=='MY' if 'targetLang' in payload['translations'][0] else True
 assert not response.get('isError',False);assert all(t['text'] and isinstance(t['text'],str) for t in trs)
 rawcalls.append({'request':b['requestFile'],'fieldCount':len(ix),'inputSHA256':sh(F/b['requestFile']),'responseSHA256':sh(F/b['responseFile']),'indexSHA256':sh(F/b['indexFile']),'envelopeKeys':list(response),'ignoredParameters':payload.get('ignoredParameters',[])})
assert len(rawcalls)==6 and sum(c['fieldCount'] for c in rawcalls)==114
for typ in ['numeric','written','actions','ordered','directions']:
 for c in rd(F/'semantic-contracts.json')[typ]:assert src[str(c['id'])]['english'][c['field']]
after=frozen();assert before==after
out={'result':'PASS','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'partition':'swamp_routes','questIDs':24,'fieldSlots':120,'sourceFields':114,'absentFields':absent,'paragraphComparisons':allParagraphs,'currentFinalHashAliasesChecked':allHashAliases,'rawCalls':rawcalls,'uaStateCount':uaStates,'upstream':upstream,'metadataReference':rd(W/'metadata-reference.json'),'checkedRootEvidenceSHA256':{n:sh(W/n) for n in ['selection.json','current-primary-own-id-metadata.json','metadata.json','installed-records.json','metadata-reference.json','maintained-pronunciations.json','maintained-identity-screen.json','upstream-reference.json','upstream-source-review.json','fresh-release.json','fresh-remote-pins.json']},'ownSourceRecords':questReceipts,'frozenBefore':before,'frozenAfter':after,'validatorReceiptSHA256':sh(O/'swamp_routes-review-raw.json'),'semanticReceiptSHA256':sh(O/'swamp_routes-review-semantic.json'),'nativeMyanmarProofreading':'pending','newPronunciations':'pending native review','currentLiveVerification':'not tested','controllerHardwareVerification':'not tested'}
wr(O/'swamp_routes-review-integrity.json',out)
print(json.dumps({k:v for k,v in out.items() if k in ['result','questIDs','fieldSlots','sourceFields','absentFields','paragraphComparisons','currentFinalHashAliasesChecked','uaStateCount']}))
