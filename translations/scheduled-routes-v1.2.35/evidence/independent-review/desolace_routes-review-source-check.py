import json,re,hashlib,datetime,sys
from pathlib import Path
W=Path(r'C:/Users/edwar/Documents/Codex/2026-11-05/what-is-our-latest-wow-addon/work/afternoon-2026-12-07');D=W/'desolace_routes';R=W.parent/'Myanmar-Forever-v1.2.35';O=W/'independent-review'
load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();ts=lambda t:hashlib.sha256(t.encode()).hexdigest() if t is not None else None
sys.path.insert(0,str(R/'tools'));from fetch_quest_sources import parse_wowhead,clean
fields=['title','detail','objective','progress','complete'];e=load(D/'english-sources.json');my=load(D/'edited.json');bound=load(D/'source-boundaries.json');root=load(W/'current-primary-own-id-metadata.json')['records'];sel=load(W/'selection.json');metadata=load(W/'metadata.json');aud={str(r['id']):r for r in load(D/'review-audit.json')};prov=load(D/'comparison-provenance.json');notes=load(D/'semantic-notes.json')['perID'];groups=load(D/'review-groups.json')['groups'];maint=load(W/'maintained-pronunciations.json');pn=load(D/'pronunciations.json');dec=json.JSONDecoder()
manifest=load(D/'frozen-artifact-hashes.json')['sha256'];assert sha(D/'frozen-artifact-hashes.json')=='b33f35eec81391fee740066e9e53be9db1eaaae7ea2fa0427485c5cb6d47a956';assert all(sha(D/f)==h for f,h in manifest.items());assert {p.name for p in D.iterdir()}==set(manifest)|{'frozen-artifact-hashes.json'}
expected=[str(r['id']) for r in sel['groups']['desolace_routes']];assert list(e)==list(my)==expected
ref=load(W/'metadata-reference.json');assert sha(W/'metadata.json')==sha(W/'installed-records.json')==ref['decodedInstalledRecordsSHA256']==ref['decodedCatalogSHA256'];assert sha(W/'summary-metadata.json')==ref['summaryMetadataSHA256'];assert len(metadata)==6098
assert all(pn[t]==maint[t] for t in pn.keys()&maint.keys()),'Maintained pronunciations overridden'
rows=[];slots=available=0;raw_seen=set();field_receipts=[]
for selected in sel['groups']['desolace_routes']:
 q=str(selected['id']);p=D/(q+'-wowhead.html');raw=p.read_text(encoding='utf8');parsed=parse_wowhead(raw);b=bound[q]
 own=[dec.raw_decode(raw[m.end():])[0] for m in re.finditer(r'\$\.extend\(\s*g_quests\['+q+r'\]\s*,\s*',raw)]
 gather=[]
 for match in re.finditer(r'WH\.Gatherer\.addData\(\s*5\s*,\s*\d+\s*,\s*',raw):
  record=dec.raw_decode(raw[match.end():])[0]
  if q in record:gather.append(record[q])
 assert len(own)==1 and own[0]['id']==int(q);assert gather and all(g==gather[0] for g in gather)
 assert own[0]==b['ownQuest']==root[q]['ownQuest'];assert gather==b['ownGathererRecords'] and gather[0]==root[q]['ownGatherer'];assert own[0]['name']==gather[0]['name_enus']==parsed['title']==metadata[q]['S']['1']
 assert own[0]['level']==metadata[q]['S']['5'] and own[0]['reqlevel']==metadata[q]['S']['4'];assert gather[0]['reqclass']==0 and gather[0]['reqrace']==0
 assert root[q]['sourceHTMLSHA256']==b['sourceHTMLSHA256']==e[q]['sourceSHA256']==sha(p)
 assert selected['installedRecord']==metadata[q]==b['installedMetadata'] and selected['metadata']==metadata[q]['S']==root[q]['installedSummary']
 assert selected['uaVariants']==b['uaVariants']==e[q]['uaVariants'];assert e[q]['UAEnglishAliases']==b['UAEnglishAliases']==list(dict.fromkeys(v['en'] for v in selected['uaVariants']))
 body=raw[raw.index('<h1 class="heading-size-1"'):];tables=[];provided=[];table_records=[]
 for table in re.findall(r'<table\b[^>]*class="icon-list"[^>]*>(.*?)</table>',body,re.S):
  for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>',table,re.S):
   td=re.search(r'<td\b[^>]*>(.*?)</td>',row,re.S)
   if not td:continue
   label=re.sub(r'\s+',' ',clean(td[1]));tables.append(label)
   item=re.search(r'href="/forever/item=(\d+)/',td[1]);qty=re.search(r'data-icon-list-quantity="(\d+)"',row)
   table_records.append({'label':label,'item':int(item[1]) if item else None,'quantity':int(qty[1]) if qty else None,'provided':'(Provided)' in label})
   if '(Provided)' in label:provided.append(label)
 assert tables==b['objectiveTableLabels'] and provided==b['providedTableLabels'],(q,'table disagreement',tables,b['objectiveTableLabels'])
 s11=metadata[q]['S'].get('11');assert b['installedProvidedItemS11']==s11
 if s11:assert len([r for r in table_records if r['provided'] and r['item']==s11 and r['quantity']==1])==1
 assert bool(s11)==bool(provided)
 state=[]
 for f in fields:
  en=e[q]['english'][f];text=my[q][f];a=aud[q]['fields'][f];pv=prov['fields'][q][f];slots+=1
  assert en==parsed[f],(q,f,'primary reparse differs')
  assert a['englishSHA256']==pv['englishSHA256']==notes[q]['englishSHA256'][f]==ts(en)
  for key in ['myanmarSHA256','editedSHA256','finalEditedSHA256','readFinalEditedSHA256','readMyanmarSHA256']:
   assert a[key]==ts(text),(q,f,key)
  assert pv['editedSHA256']==notes[q]['reviewedMyanmarSHA256'][f]==ts(text)
  if en is None:
   assert text is None and pv['rawDeepLSHA256'] is None;state.append({'field':f,'state':'unavailable','englishSHA256':None,'myanmarSHA256':None});continue
  available+=1
  assert text and len(re.split(r'\n\s*\n',en))==len(re.split(r'\n\s*\n',text)),(q,f,'paragraph count')
  markers=lambda s:sorted(re.findall(r'<(?:name|race|class)>',s))
  assert markers(en)==markers(text),(q,f,'marker mismatch')
  stripmarkers=lambda s:re.sub(r'<(?:name|race|class)>','',s)
  assert [stripmarkers(en).count(c) for c in '<>*']==[stripmarkers(text).count(c) for c in '<>*'],(q,f,'stage marker mismatch')
  assert sorted(re.findall(r'\d+',en))==sorted(re.findall(r'\d+',text)),(q,f,'numeric text')
  request=load(D/pv['rawDeepLRequestFile']);response=load(D/pv['rawDeepLResponseFile'])['structuredContent'];index=load(D/pv['rawDeepLIndexFile']);ix=pv['requestIndex'];oi=pv['responseIndex'];ti=pv['responseTargetIndex']
  assert request['text'][ix]==index[ix]['text']==en and index[ix]['id']==int(q) and index[ix]['field']==f
  assert request['targetLangs']==['MY'] and 'sourceLang' not in request and len(request['text'])<=50 and sum(map(len,request['text']))<5000
  rawtext=response['translations'][ti]['translations'][oi]['text'];assert ts(rawtext)==pv['rawDeepLSHA256']==a['authorOriginalRawDeepLSHA256'];assert pv['rawEnglishToProposal']=={'englishSHA256':ts(en),'rawDeepLSHA256':ts(rawtext)}
  pair=(pv['rawDeepLRequestFile'],ix);assert pair not in raw_seen;raw_seen.add(pair)
  state.append({'field':f,'state':'available','englishSHA256':ts(en),'myanmarSHA256':ts(text),'rawDeepLSHA256':ts(rawtext),'requestFile':pv['rawDeepLRequestFile'],'requestIndex':ix})
 for group in groups:
  if int(q) in group['questIDs']:
   assert group['finalSourceHashes'][q]==sha(p)
   for f in fields:assert group['finalReviewedFieldHashes'][q][f]==ts(my[q][f])
 rows.append({'id':int(q),'primarySourceSHA256':sha(p),'ownQuest':own[0],'allOwnType5GathererRecords':gather,'installedSummary':metadata[q]['S'],'installedRecordSHA256':ts(json.dumps(metadata[q],ensure_ascii=False,sort_keys=True)),'tables':table_records,'states':state,'primaryProgressLayout':'direct-heading' if q in ['92811','92812'] else ('hidden-reply' if e[q]['english']['progress'] else 'absent'),'secondary':'HTTP403; no secondary HTML or alternate text used','allUAvariants':len(selected['uaVariants'])})
for batch in prov['batchFiles']:
 for f,h in [('requestFile','requestSHA256'),('responseFile','responseSHA256'),('indexFile','indexSHA256')]:assert sha(D/batch[f])==batch[h]
 req=load(D/batch['requestFile']);assert batch['fields']==len(req['text']) and batch['characters']==sum(map(len,req['text']))
 assert all((batch['requestFile'],i) in raw_seen for i in range(len(req['text'])))
for contract in load(D/'identity-contracts.json')['contracts']:
 q=str(contract['id']);f=contract['field'];assert contract['myanmarSHA256']==ts(my[q][f]);assert all(t.casefold() in e[q]['english'][f].casefold() for t in contract['englishTerms'])
assert slots==90 and available==len(raw_seen)==81
assert all(sha(D/f)==h for f,h in manifest.items())
out={'result':'PASS','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'partition':'desolace_routes','fieldSlots':slots,'availableFields':available,'unavailableFields':slots-available,'allAvailableFieldsExactPrimaryReparse':True,'allOwnIDType5GathererAndInstalledMetadata':True,'allFiveRawDeepLRequestResponseIndexChains':True,'everyActualRawInputAccountedOnce':len(raw_seen),'allCurrentAuditHashAliases':True,'paragraphsStageMarkersPlayerMarkersNumericText':True,'maintainedBaseOverrides':[],'all59FrozenBeforeAfter':True,'sourceRecords':rows,'rootPins':{f:sha(W/f) for f in ['selection.json','metadata-reference.json','metadata.json','installed-records.json','summary-metadata.json','upstream-reference.json','current-primary-own-id-metadata.json','maintained-pronunciations.json']},'upstreamReference':load(W/'upstream-reference.json'),'metadataReference':ref,'caveat':'Assisted source and translation integrity review; not native proofreading or current live/controller verification.'}
(O/'desolace_routes-review-source-proof.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps({k:v for k,v in out.items() if k not in ['sourceRecords','rootPins','upstreamReference','metadataReference']},ensure_ascii=False))
for row in rows:print(row['id'],row['ownQuest']['level'],row['ownQuest']['reqlevel'],row['ownQuest'].get('side'),[(t['label'],t['quantity']) for t in row['tables']])