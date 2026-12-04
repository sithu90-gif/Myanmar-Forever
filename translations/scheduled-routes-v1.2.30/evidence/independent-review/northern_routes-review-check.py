import copy,datetime,hashlib,html,json,re,sys,zipfile
from pathlib import Path
D=Path(__file__).resolve().parent; W=D.parent; P=W/'northern_routes'; ROOT=W.parents[1]; R=ROOT/'work/Myanmar-Forever-v1.2.30'
FIELDS=['title','detail','objective','progress','complete']
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
tsha=lambda t:hashlib.sha256(t.encode('utf8')).hexdigest() if t is not None else None
write=lambda p,v:p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
def frozen():
 m=read(P/'frozen-artifact-hashes.json'); assert sha(P/'frozen-artifact-hashes.json')=='5d59f6019ea25cdc6bc0402a9b8a821e9bcb4163d356da2f4c0ffcb2b5a4b150'
 assert len(m['sha256'])==70
 for n,h in m['sha256'].items():assert sha(P/n)==h,('Frozen mutation',n)
 return {'manifestSHA256':sha(P/'frozen-artifact-hashes.json'),'files':len(m['sha256']),'allMatch':True}
before=frozen();sys.path.insert(0,str(R/'tools'));import build_release as b
from fetch_quest_sources import parse_wowhead,clean
from audit_coverage import load_ua
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'));from linguistic_lint import lint
ed=read(P/'edited.json');en=read(P/'english-sources.json');san=read(P/'source-sanity.json');bounds=read(P/'source-boundaries.json');sel=read(W/'selection.json');meta=read(W/'metadata.json');current=read(W/'current-primary-own-id-metadata.json')['records'];notes=read(P/'semantic-notes.json');audit={str(x['id']):x for x in read(P/'review-audit.json')};prov=read(P/'comparison-provenance.json')
expected=[540,542,535,500,504,512,523,537,551,554,642,682,684,685,673];assert set(ed)==set(en)==set(map(str,expected));assert sel['reviewGroups']['northern_routes']==[expected[:8],expected[8:]];assert not read(P/'held-fields.json')
pin=read(W/'upstream-reference.json');catalog=ROOT/'work/upstream'/pin['version']/'UA_Forever/entries/forever/cliend_db/quests.lua';package=ROOT/'work/upstream'/('UA_Forever-'+pin['version']+'.zip')
assert sha(package)==pin['assetSHA256'];assert sha(catalog)==pin['catalogSHA256']
with zipfile.ZipFile(package) as z:
 member=next(n for n in z.namelist() if n.endswith('entries/forever/cliend_db/quests.lua'));assert hashlib.sha256(z.read(member)).hexdigest()==pin['catalogSHA256']
ua,counts=load_ua(catalog);oldUA,_=load_ua(ROOT/'work/upstream/1.1.4/UA_Forever/entries/forever/cliend_db/quests.lua')
metapin=read(W/'metadata-reference.json');assert sha(W/'metadata.json')==metapin['decodedCatalogSHA256']==sha(W/'installed-records.json');assert len(meta)==metapin['questCount']==6098;assert sha(W/'summary-metadata.json')==metapin['summaryMetadataSHA256']
dec=json.JSONDecoder();facts=[];secondaryFields=0;changed=[]
for q in map(str,expected):
 raw=(P/(q+'-wowhead.html')).read_text(encoding='utf8');p=parse_wowhead(raw);assert p==en[q]['english'];assert sha(P/(q+'-wowhead.html'))==en[q]['sourceHTMLSHA256']==en[q]['sourceSHA256']==current[q]['sourceHTMLSHA256']
 own=[dec.raw_decode(raw[m.end():])[0] for m in re.finditer(r'\$\.extend\(g_quests\['+q+r'\],\s*',raw)];assert own and all(x==own[0] for x in own);assert own[0]==san[q]['ownGQuest']==current[q]['ownQuest']==bounds[q]['ownQuestMetadata'];assert own[0]['id']==int(q) and own[0]['name']==p['title'];assert not re.search(r'<NYI>|REUSE ME|\bUnused\b',p['title'],re.I)
 gather=[]
 for m in re.finditer(r'WH\.Gatherer\.addData\(\s*5\s*,\s*\d+\s*,\s*',raw):
  table=dec.raw_decode(raw[m.end():])[0]
  if q in table:gather.append(table[q])
 assert gather and all(x==gather[0] for x in gather);assert gather==san[q]['allOwnGatherer5_16']==bounds[q]['everyOwnGatherer5_16'];assert gather[0]==current[q]['ownGatherer'];assert gather[0]['_side']==own[0]['side'] and gather[0]['reqclass']==gather[0]['reqrace']==0
 assert meta[q]==san[q]['installedRecord'];assert meta[q]['S']==san[q]['installedSummary'];assert san[q]['preQuestGroupRecord12']==meta[q].get('12') and san[q]['preQuestSingleRecord13']==meta[q].get('13') and san[q]['nextQuestInChainS22']==meta[q]['S'].get('22')
 selected=next(x for x in sel['groups']['northern_routes'] if str(x['id'])==q);assert selected['uaVariants']==ua[int(q)]==san[q]['uaVariants'];assert bounds[q]['UAvariantCount']==len(ua[int(q)])
 if oldUA.get(int(q))!=ua[int(q)]:changed.append(int(q))
 a=raw.index('<h1 class="heading-size-1"');z=raw.index('<h2',a);body=raw[a:z];assert body==san[q]['objectiveHTML'];rows=[]
 for qty,row in re.findall(r'<tr[^>]*data-icon-list-quantity="([^" ]+)"[^>]*>(.*?)</tr>',body,re.S):rows.append({'quantity':int(qty),'label':html.unescape(re.sub(r'<[^>]+>','',row)).strip(),'links':[{'url':url,'label':html.unescape(re.sub('<[^>]*>','',label))} for url,label in re.findall(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>',row,re.S)]})
 assert rows==bounds[q]['objectiveTableRows'];aliases={p['title']}|{v['en'] for v in ua[int(q)]}
 for line in own[0].get('envChange',{}).get('lines',[]):
  if line.startswith('Renamed from '):aliases.add(line[len('Renamed from '):])
 assert set(en[q]['aliases'])==aliases
 ref=en[q]['references'].get('sixty',{});secondary={}
 if 'english' in ref:
  sr=(P/(q+'-sixty.html')).read_text(encoding='utf8');assert sha(P/(q+'-sixty.html'))==ref['sha256']
  patterns={'title':r'<h1[^>]*>(.*?)</h1>','objective':r'<article[^>]*>\s*<p class="preserve-lines">(.*?)</p>'}
  patterns.update({f:rf'<h2>{h}</h2>\s*<p class="preserve-lines">(.*?)</p>' for f,h in [('detail','Description'),('progress','Progress'),('complete','Completion')]})
  secondary={f:clean(m[1]) or None if (m:=re.search(pat,sr,re.S)) else None for f,pat in patterns.items()};assert secondary==ref['english'];secondaryFields+=sum(t is not None for t in secondary.values())
 else:assert q in ['542','684'] and ref.get('error')
 for f in FIELDS:
  e=p[f];t=ed[q][f];assert e and t
  assert audit[q]['fields'][f]['englishSHA256']==prov['fields'][q][f]['englishSHA256']==notes[q]['sourceEnglishSHA256'][f]==tsha(e)
  for k in ['myanmarSHA256','editedSHA256','finalEditedSHA256']:assert audit[q]['fields'][f][k]==tsha(t),(q,f,k)
  assert notes[q]['reviewedEditedSHA256'][f]==prov['fields'][q][f]['editedSHA256']==tsha(t)
  assert re.findall(r'<[^>]+>',e)==re.findall(r'<[^>]+>',t),(q,f,'markers')
  assert re.findall(r'\d+',e)==re.findall(r'\d+',t),(q,f,'digits')
  assert len(re.findall(r'\n\s*\n',e))==len(re.findall(r'\n\s*\n',t)),(q,f,'paragraphs')
  bd=bounds[q]['primaryFieldBoundaries'][f];assert bd['sourceEnglishSHA256']==tsha(e) and bd['paragraphSeparators']==re.findall(r'\n\s*\n',e) and bd['substitutionMarkers']==re.findall(r'<[^>]+>',e)
  if f in ['progress','complete']:assert ('lknlksndgg-'+('completion' if f=='complete' else f)) in raw
  b.validate_fields(q,ed[q],en[q],audit[q],set())
 facts.append({'id':int(q),'ownQuest':own[0],'allOwnGatherer':gather,'installedSummary':meta[q]['S'],'installedObjective':meta[q].get('8'),'preQuestGroup':meta[q].get('12'),'preQuestSingle':meta[q].get('13'),'nextQuestInChain':meta[q]['S'].get('22'),'sourceAliases':sorted(aliases),'objectiveTable':rows,'secondaryAvailable':list(f for f,t in secondary.items() if t),'secondaryDifferences':bounds[q]['secondaryDifferences'],'sourceHTMLSHA256':sha(P/(q+'-wowhead.html'))})
assert not lint(ed,read(P/'pronunciations.json'),read(P/'annotation-exceptions.json'))
# Execute the exact root verifier, redirecting only its final output target.
vp=W/'verify_workers.py';src=vp.read_text(encoding='utf8');needle="(W/filename if len(groups)==3 else W/groups[0]/filename).write_text";assert src.count(needle)==1
rawpath=D/'northern_routes-review-raw.json';patched=src.replace(needle,"Path("+repr(str(rawpath))+").write_text")
save=sys.argv[:];sys.argv=[str(vp),'northern_routes'];exec(compile(patched,str(vp),'exec'),{'__name__':'__main__','__file__':str(vp)});sys.argv=save
# Execute source-bound author semantic checks with only the receipt destination redirected.
sp=P/'check_semantics.py';src=sp.read_text(encoding='utf8');needle="(D/'semantic-check-receipt.json').write_text";assert src.count(needle)==1
sempath=D/'northern_routes-review-semantics.json';patched=src.replace(needle,"Path("+repr(str(sempath))+").write_text");exec(compile(patched,str(sp),'exec'),{'__name__':'__main__','__file__':str(sp)})
# A separate all-slot raw chain pass supplements the original verifier and canonical aliases.
rawrows=[];seen=set();detected=[]
for q in map(str,expected):
 for f in FIELDS:
  v=prov['fields'][q][f];rq=read(P/v['rawDeepLRequestFile']);rs=read(P/v['rawDeepLResponseFile']);ix=read(P/v['rawDeepLIndexFile']);assert not rs.get('isError');assert 'sourceLang' not in rq and 'sourceLangs' not in rq
  ri=v['requestIndex'];oi=v['responseIndex'];ti=v['responseTargetIndex'];actual=rs['structuredContent']['translations'][ti]['translations'][oi];assert rq['text'][ri]==ix[ri]['text']==en[q]['english'][f];assert ix[ri]['id']==q and ix[ri]['field']==f and ix[ri]['englishSHA256']==tsha(rq['text'][ri]);assert tsha(actual['text'])==v['rawDeepLSHA256']==audit[q]['fields'][f]['rawDeepLSHA256']
  pair=(v['rawDeepLRequestFile'],ri);assert pair not in seen;seen.add(pair)
  if actual['detectedSourceLanguage']!='EN':detected.append({'id':int(q),'field':f,'detectedSourceLanguage':actual['detectedSourceLanguage'],'source':rq['text'][ri],'rawText':actual['text'],'editorialText':ed[q][f]})
  payloads=[json.loads(x['text']) for x in rs['content'] if x.get('type')=='text' and x.get('text','').startswith('{"translations"')];assert payloads and payloads[0]==rs['structuredContent']
  rawrows.append({'id':int(q),'field':f,'englishSHA256':tsha(rq['text'][ri]),'rawDeepLSHA256':tsha(actual['text']),'editedSHA256':tsha(ed[q][f]),'request':v['rawDeepLRequestFile'],'index':ri,'detectedSourceLanguage':actual['detectedSourceLanguage']})
assert len(seen)==75
maintain=read(W/'maintained-pronunciations.json');assert len(maintain)==5594
patterns=[(term,re.compile(r'(?<![A-Za-z])'+re.escape(term)+r'(?![A-Za-z])',re.I)) for term in maintain if len(term)>2];broad=[]
for q in map(str,expected):
 for f in FIELDS:
  missing=[term for term,pat in patterns if pat.search(en[q]['english'][f]) and term.casefold() not in ed[q][f].casefold()]
  if missing:broad.append({'id':int(q),'field':f,'missingMaintainedEnglishMatches':missing})
for term,pron in read(P/'pronunciations.json').items():
 if term in maintain:assert maintain[term]==pron,(term,'whole maintained pronunciation differs')
assert not read(P/'maintained-identity-screen.json')['unresolved']
after=frozen();report={'result':'PASS','partition':'northern_routes','frozenBefore':before,'frozenAfter':after,'questIDs':15,'fieldSlots':75,'sourcedFields':75,'enabledFields':75,'heldFields':0,'sourceFacts':facts,'primaryReparsedFields':75,'secondaryReparsedFields':secondaryFields,'upstreamPins':pin,'upstreamTableCounts':counts,'selectedUpstreamChangesSince1_1_4':changed,'metadataPins':metapin,'scopedVerifier':{'originalFileSHA256':sha(vp),'onlyFinalWriteTargetChanged':True,'receipt':str(rawpath),'receiptSHA256':sha(rawpath)},'semanticVerifier':{'originalFileSHA256':sha(sp),'onlyFinalWriteTargetChanged':True,'receipt':str(sempath),'receiptSHA256':sha(sempath)},'canonicalFieldAndRawProvenance':rawrows,'detectedSourceLanguageExceptions':detected,'broadMaintainedScreenRows':broad,'broadMaintainedScreenRowsSHA256':tsha(json.dumps(broad,ensure_ascii=False,sort_keys=True,separators=(',',':'))),'maintainedTermCount':len(maintain),'linguisticLint':'PASS','validateFields':'PASS','markersDigitsParagraphs':'PASS','nativeMyanmarProofreading':'pending','currentLiveVerification':'not tested','controllerHardwareVerification':'not tested','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat()}
write(D/'northern_routes-review-checks.json',report)
print(json.dumps({k:report[k] for k in ['result','fieldSlots','primaryReparsedFields','secondaryReparsedFields','selectedUpstreamChangesSince1_1_4','detectedSourceLanguageExceptions','broadMaintainedScreenRowsSHA256']},ensure_ascii=False))

