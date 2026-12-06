from pathlib import Path
import json,hashlib,re,sys,zipfile,datetime,contextlib,io
ROOT=Path.cwd();W=ROOT/'work/morning-2026-12-07';P=W/'desolace_routes';O=W/'independent-review';R=ROOT/'work/Myanmar-Forever-v1.2.34'
rd=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
hs=lambda s:hashlib.sha256(s.encode('utf8')).hexdigest() if s is not None else None
def wr(n,v):(O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
manifest=rd(P/'frozen-artifact-hashes.json');before={n:sha(P/n) for n in manifest['sha256']};assert before==manifest['sha256']
assert set(before)=={f.relative_to(P).as_posix() for f in P.rglob('*') if f.is_file() and f.name!='frozen-artifact-hashes.json'}
# Preserve every validator expression and branch; redirect its one terminal report write only.
validator=W/'verify_workers.py';code=validator.read_text(encoding='utf8');old="(W/filename if len(groups)==3 else W/groups[0]/filename).write_text";new="(W/'independent-review/desolace_routes-review-raw.json').write_text";assert code.count(old)==1
argv=sys.argv;sys.argv=[str(validator),'desolace_routes'];exec(compile(code.replace(old,new),str(validator),'exec'),{'__file__':str(validator),'__name__':'__main__'});sys.argv=argv
# Reexecute all of the author's actual 57 bad controls, likewise redirecting only its report.
controls=P/'check_author_contracts.py';code=controls.read_text(encoding='utf8');old="(W/'contract-negative-cases.json').write_text";new="(W.parent/'independent-review/desolace_routes-review-controls.json').write_text";assert code.count(old)==1
exec(compile(code.replace(old,new),str(controls),'exec'),{'__file__':str(controls),'__name__':'__main__'})
assert len(rd(O/'desolace_routes-review-controls.json')['negativeCases'])==57
sys.path.insert(0,str(R/'tools'));from fetch_quest_sources import parse_wowhead,clean
from audit_coverage import load_ua
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'));from linguistic_lint import lint
english=rd(P/'english-sources.json');edited=rd(P/'edited.json');audit={str(x['id']):x for x in rd(P/'review-audit.json')};prov=rd(P/'comparison-provenance.json');bounds=rd(P/'source-boundaries.json');sanity=rd(P/'source-sanity.json');notes=rd(P/'semantic-notes.json');selection=rd(W/'selection.json')['groups']['desolace_routes'];current=rd(W/'current-primary-own-id-metadata.json')['records'];installed=rd(W/'installed-records.json');fresh=rd(O/'desolace_routes-review-current-sources/fetched.json');maintained=rd(W/'maintained-pronunciations.json');pron=rd(P/'pronunciations.json')
assert not lint(edited,pron,rd(P/'annotation-exceptions.json'))
assert all(pron[k]==v for k,v in maintained.items() if k in pron)
upstream=rd(W/'upstream-reference.json');package=ROOT/'work/upstream/UA_Forever-1.2.1.zip';catalog=ROOT/'work/upstream/1.2.1/UA_Forever/entries/forever/cliend_db/quests.lua';api=rd(O/'desolace_routes-review-upstream-api.json')
assert api['version']==upstream['version']=='1.2.1' and api['commit']==upstream['commit']
assert sha(package)==upstream['assetSHA256'] and sha(catalog)==upstream['catalogSHA256']
assert api['package'][0]['bytes']==package.stat().st_size and api['package'][0]['digest']=='sha256:'+sha(package)
with zipfile.ZipFile(package) as z:
 member=next(n for n in z.namelist() if n.endswith('entries/forever/cliend_db/quests.lua'));assert hashlib.sha256(z.read(member)).hexdigest()==sha(catalog)
ua,_=load_ua(catalog);mr=rd(W/'metadata-reference.json');assert sha(W/'metadata.json')==sha(W/'installed-records.json')==mr['decodedCatalogSHA256'];assert sha(W/'summary-metadata.json')==mr['summaryMetadataSHA256']
toc=Path('C:/Program Files (x86)/World of Warcraft/_forever_/Interface/AddOns/QuestieDB/QuestieDB_Forever.toc');assert sha(toc)==mr['tocSHA256']
rows=[];dec=json.JSONDecoder();slotcount=0;available=0
for row in selection:
 q=str(row['id']);raw=(P/(q+'-wowhead.html')).read_text(encoding='utf8');own=[dec.raw_decode(raw[m.end():])[0] for m in re.finditer(r'\$\.extend\(g_quests\['+q+r'\],\s*',raw)];assert own and all(x==own[0] for x in own)
 gather=[]
 for m in re.finditer(r'WH\.Gatherer\.addData\(\s*5\s*,\s*\d+\s*,\s*',raw):
  values=dec.raw_decode(raw[m.end():])[0]
  if q in values:gather.append(values[q])
 assert gather and all(x==gather[0] for x in gather)
 assert own[0]==current[q]['ownQuest']==sanity[q]['ownQuest'] and gather[0]==current[q]['ownGatherer']==sanity[q]['ownGatherer']
 assert own[0]['id']==int(q) and own[0]['name']==gather[0]['name_enus']==english[q]['english']['title']
 assert row['installedRecord']==installed[q] and row['metadata']==installed[q]['S']
 assert row['uaVariants']==ua[int(q)]
 assert parse_wowhead(raw)==english[q]['english']==fresh[q]['references']['wowhead']['english']
 assert fresh[q]['references']['sixty']['error']=='HTTP Error 403: Forbidden'
 assert sha(P/(q+'-wowhead.html'))==english[q]['sourceHTMLSHA256']==sanity[q]['sourceHTMLSHA256']==bounds[q]['sourceHTMLSHA256']
 tables=[]
 for m in re.finditer(r'<tr data-icon-list-quantity="(\d+)"[^>]*>(.*?)</tr>',raw,re.S):
  a=re.search(r'href="[^"]*(item|npc|object)[=/](\d+)[^"]*"[^>]*>(.*?)</a>',m[2],re.S)
  if a:tables.append({'kind':a[1],'id':int(a[2]),'label':clean(a[3]),'quantity':int(m[1]),'provided':'(Provided)' in m[2] or 'Provided item:' in raw[max(0,m.start()-300):m.start()]})
 assert tables==bounds[q]['objectiveTables']==sanity[q]['objectiveTables']
 provided=row['metadata'].get('11');assert provided==bounds[q]['providedS11']
 if provided:assert any(t['id']==provided and t['provided'] for t in tables)
 slots={}
 for f,en in english[q]['english'].items():
  t=edited[q][f];a=audit[q]['fields'][f];pf=prov['fields'][q][f];slotcount+=1;available+=en is not None
  assert a['englishSHA256']==pf['englishSHA256']==bounds[q]['fields'][f]['englishSHA256']==notes[q]['englishHashes'][f]==hs(en)
  for k in ['myanmarSHA256','editedSHA256','finalEditedSHA256']:assert a[k]==hs(t),(q,f,k)
  assert pf['editedSHA256']==bounds[q]['fields'][f]['editedSHA256']==notes[q]['reviewedEditedHashes'][f]==hs(t)
  assert a['rawDeepLSHA256']==pf['rawDeepLSHA256']
  if en is None:assert t is None and a['sourceState']=='unavailable' and not re.search('lknlksndgg-'+('completion' if f=='complete' else f),raw)
  else:
   assert en.count('\n\n')==t.count('\n\n')
   assert re.findall(r'<(?:name|race|class|priest/priestess)>',en)==re.findall(r'<(?:name|race|class|priest/priestess)>',t)
   stage=lambda x:re.findall(r'<(?!name>|race>|class>|priest/priestess>)[^>]*>',x)
   assert len(stage(en))==len(stage(t))
  slots[f]={'englishSHA256':hs(en),'reviewedMyanmarSHA256':hs(t),'state':'enabled' if en is not None else 'unavailable'}
 rows.append({'id':int(q),'ownQuest':own[0],'ownGatherer':gather[0],'installedSummary':row['metadata'],'UAStates':[{f:bool(v.get(f)) for f in edited[q]} for v in ua[int(q)]],'UAEnglishTitles':[v['en'] for v in ua[int(q)]],'UAfactions':[v.get('faction') for v in ua[int(q)]],'providedS11':provided,'actualTables':tables,'slots':slots})
assert slotcount==65 and available==60
# Independent exact raw chain coverage and all request entries accounted for once.
seen=set()
for batch in prov['batchFiles']:
 for key in ['request','response','index']:assert sha(P/batch[key+'File'])==batch[key+'SHA256']
 req=rd(P/batch['requestFile']);req=req.get('request',req);res=rd(P/batch['responseFile']);res=res.get('structuredContent',res);ix=rd(P/batch['indexFile']);ix=ix.get('fields',[]) if isinstance(ix,dict) else ix
 assert req['targetLangs']==['MY'] and 'sourceLang' not in req and len(req['text'])==len(ix)==len(res['translations'][0]['translations'])==batch['texts']
 for i,x in enumerate(ix):
  q=str(x['id']);f=x['field'];en=english[q]['english'][f];pf=prov['fields'][q][f];out=res['translations'][0]['translations'][i]['text']
  assert (q,f) not in seen;seen.add((q,f));assert x['text']==req['text'][i]==en
  assert pf['rawDeepLRequestFile']==batch['requestFile'] and pf['requestIndex']==i and pf['responseIndex']==i and pf['responseTargetIndex']==0
  assert hs(out)==pf['rawDeepLSHA256'] and pf['editedSHA256']==hs(edited[q][f])
assert len(seen)==60
# A recorded frozen raw fetcher JSON has CRLF. Preserve it as raw tool output.
formatting=[]
for n in before:
 p=P/n
 if p.suffix=='.json':
  rd(p)
  if b'\r' in p.read_bytes():formatting.append(n)
assert formatting==['fetched.json']
for p in P.glob('*.py'):assert all(s==s.rstrip() for s in p.read_text(encoding='utf8').splitlines())
after={n:sha(P/n) for n in before};assert before==after
out={'result':'PASS','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'partition':'desolace_routes','fieldSlots':65,'sourcedFields':60,'enabledFields':60,'unavailableFields':5,'formalHolds':0,'frozenFiles':len(before),'frozenManifestSHA256':sha(P/'frozen-artifact-hashes.json'),'frozenBefore':before,'frozenAfter':after,'validatorSHA256':sha(validator),'authorControlsSHA256':sha(controls),'redirect':'Only terminal write destination changed in executed validators; every validation expression and branch preserved.','negativeControls':57,'sourceReview':rows,'freshFetchFilesSHA256':{p.name:sha(p) for p in (O/'desolace_routes-review-current-sources').glob('*')},'upstreamPackageSHA256':sha(package),'upstreamCatalogSHA256':sha(catalog),'metadataReference':mr,'rawChainFields':len(seen),'maintainedPronunciationsSHA256':sha(W/'maintained-pronunciations.json'),'frozenRawCRLF':formatting,'rawFormattingDisposition':'Raw repository fetcher output preserved byte-for-byte; valid UTF8 JSON. No enabled text issue. Root will record raw-evidence-formatting disposition.','nativeMyanmarProofreading':'pending','newPronunciationNativeReview':'pending','currentLiveVerification':'not tested','controllerVerification':'not tested'}
wr('desolace_routes-review-checks.json',out)
print(json.dumps({k:out[k] for k in ['result','fieldSlots','sourcedFields','enabledFields','unavailableFields','formalHolds','frozenFiles','negativeControls','rawChainFields','frozenRawCRLF']}))
