from pathlib import Path
import json,sys,re,hashlib,datetime,copy,runpy
ROOT=Path.cwd();W=ROOT/'work/morning-2026-12-04';P=W/'dalaran_routes';OUT=W/'independent-review';R=ROOT/'work/Myanmar-Forever-v1.2.28'
load=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
tsha=lambda t:hashlib.sha256(t.encode('utf-8')).hexdigest() if t is not None else None
write=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
FIELDS=['title','detail','objective','progress','complete']
manifest=load(P/'frozen-artifact-hashes.json')
def freeze():
 failures=[n for n,h in manifest['sha256'].items() if not (P/n).is_file() or sha(P/n)!=h]
 assert not failures,failures
 return {'result':'PASS','files':len(manifest['sha256']),'manifestSHA256':sha(P/'frozen-artifact-hashes.json'),'editedSHA256':sha(P/'edited.json'),'allMatched':True}
before=freeze()
assert before['manifestSHA256']=='967b6a4bbe21e371e5490d2eae84d01686eecffcb368890c999e374fe7ece6e0'
assert before['editedSHA256']=='2f04d510bac6bd7a75ab16548cd04cc4dfe8ac250d3303f45f9bc5042331ce24'
sys.path.insert(0,str(R/'tools'));from fetch_quest_sources import parse_wowhead,clean
sel=load(W/'selection.json');rows=sel['groups']['dalaran_routes'];en=load(P/'english-sources.json');my=load(P/'edited.json');bounds=load(P/'source-boundaries.json');current=load(W/'current-primary-own-id-metadata.json')['records'];metadata=load(W/'metadata.json');fetch=load(P/'fetched.json')
assert list(my)==[str(x['id']) for x in rows]
source=[];dec=json.JSONDecoder();slot_checks=[];secondary_differences=[]
for row in rows:
 q=str(row['id']);raw=(P/(q+'-wowhead.html')).read_text(encoding='utf-8');plain=re.sub(r'<script\b[^>]*>.*?</script>','',raw,flags=re.S|re.I)
 own=[dec.raw_decode(raw[m.end():])[0] for m in re.finditer(r'\$\.extend\(g_quests\['+q+r'\],\s*',raw)]
 gather=[]
 for m in re.finditer(r'WH\.Gatherer\.addData\(\s*5\s*,\s*\d+\s*,\s*',raw):
  table=dec.raw_decode(raw[m.end():])[0]
  if q in table:gather.append(table[q])
 assert own and all(x==own[0] for x in own) and gather and all(x==gather[0] for x in gather)
 assert own[0]==bounds[q]['ownExtend']==current[q]['ownQuest']
 assert gather==bounds[q]['ownGathererEntries'] and gather[0]==current[q]['ownGatherer']
 assert own[0]['id']==int(q) and own[0]['reqlevel']==metadata[q]['S']['4'] and own[0]['level']==metadata[q]['S']['5']
 assert own[0]['name']==en[q]['en']==parse_wowhead(raw)['title']
 assert not re.search(r'<NYI>|REUSE ME|\bUnused\b',own[0]['name'],re.I)
 assert parse_wowhead(raw)==en[q]['english']
 assert sha(P/(q+'-wowhead.html'))==en[q]['sourceSHA256']==en[q]['sourceHTMLSHA256']
 aliases=sorted({v['en'] for v in row['uaVariants'] if v.get('en')});assert aliases==en[q]['englishAliases']
 header=re.search(r'<h1[^>]*class="heading-size-1"[^>]*>.*?(?=<h2[^>]*>Description</h2>)',plain,re.S)[0]
 tables=[clean(x) for x in re.findall(r'<table\b[^>]*>(.*?)</table>',header,re.S|re.I)]
 assert tables==bounds[q]['tableLabels'],(q,tables,bounds[q]['tableLabels'])
 for f in FIELDS:
  state=bounds[q]['states'][f];e=en[q]['english'][f];m=my[q][f]
  assert state['englishSHA256']==tsha(e)
  if e is not None:
   start,end=state['normalizedHTMLCharacterOffsets'];segment=plain[start:end]
   assert segment==state['rawSegment'] and tsha(segment)==state['rawSegmentSHA256'],(q,f,'raw boundary')
   assert clean(segment)==e
   assert len(e.split('\n\n'))==len(m.split('\n\n')),(q,f,'paragraphs')
   em=re.findall(r'<(?:name|race|class|priest|priestess)>',e);mm=re.findall(r'<(?:name|race|class|priest|priestess)>',m);assert em==mm,(q,f,'markers')
   es=[x for x in re.findall(r'<[^>]+>',e) if x not in em];ms=[x for x in re.findall(r'<[^>]+>',m) if x not in mm];assert len(es)==len(ms),(q,f,'stage directions')
  else: assert m is None
  slot_checks.append({'id':int(q),'field':f,'englishSHA256':tsha(e),'reviewedMyanmarSHA256':tsha(m),'sourceState':'available' if e is not None else 'unavailable'})
 ref=en[q]['references']['sixty'];sec=P/(q+'-sixty.html')
 if 'error' in ref:
  assert not sec.exists() and ref==fetch[q]['references']['sixty'];secondary={'status':'unavailable','error':ref['error']}
 else:
  text=sec.read_text(encoding='utf-8');assert sha(sec)==ref['sha256']
  patterns={'title':r'<h1[^>]*>(.*?)</h1>','objective':r'<article[^>]*>\s*<p class="preserve-lines">(.*?)</p>'}
  patterns.update({f:rf'<h2>{heading}</h2>\s*<p class="preserve-lines">(.*?)</p>' for f,heading in [('detail','Description'),('progress','Progress'),('complete','Completion')]})
  reparsed={f:clean(m[1]) or None if (m:=re.search(pat,text,re.S)) else None for f,pat in patterns.items()}
  assert reparsed==ref['english']
  dif=[f for f in FIELDS if reparsed[f]!=en[q]['english'][f]]
  secondary={'status':'reparsed','sha256':sha(sec),'differencesFromPrimary':dif}
  for f in dif:secondary_differences.append({'id':int(q),'field':f,'primary':en[q]['english'][f],'secondary':reparsed[f]})
 source.append({'id':int(q),'primaryHTMLSHA256':sha(P/(q+'-wowhead.html')),'quest':own[0],'gatherer':gather[0],'tableLabels':tables,'UAEnglishAliases':aliases,'UAFields':[f for f in FIELDS if any(v.get(f) for v in row['uaVariants'])],'primaryFields':[f for f in FIELDS if en[q]['english'][f] is not None],'secondary':secondary})
# Execute actual worker verifier; only its final output destination is redirected.
vp=W/'verify_workers.py';code=vp.read_text(encoding='utf-8');old="(W/filename if len(groups)==3 else W/groups[0]/filename).write_text("
assert code.count(old)==1
new="(W/'independent-review'/'dalaran_routes-review-raw.json').write_text("
savedargv=sys.argv;sys.argv=[str(vp),'dalaran_routes']
try:exec(compile(code.replace(old,new),str(vp),'exec'),{'__file__':str(vp),'__name__':'__main__'})
finally:sys.argv=savedargv
# Execute actual author semantic validator with only final receipt write redirected.
sp=P/'check_semantics.py';code=sp.read_text(encoding='utf-8');old='(P/"semantic-check-receipt.json").write_text('
assert code.count(old)==1
exec(compile(code.replace(old,'(P.parent/"independent-review"/"dalaran_routes-review-semantic.json").write_text('),str(sp),'exec'),{'__file__':str(sp),'__name__':'__main__'})
# Independently trace all canonical aliases and the complete raw request/index/response chain.
prov=load(P/'comparison-provenance.json');audit={str(x['id']):x for x in load(P/'review-audit.json')};screen=load(P/'maintained-identity-screen.json')['fields'];seen=set();batches=[]
for prefix in load(P/'deepl-batch-list.json'):
 rq=load(P/(prefix+'-request.json'));ix=load(P/(prefix+'-index.json'));ix=ix.get('fields',ix) if isinstance(ix,dict) else ix
 rr=load(P/(prefix+'-response.json'));out=rr.get('structuredContent',rr)
 assert rq['targetLangs']==['MY'] and 'sourceLang' not in rq and not rq.get('customInstructions')
 assert len(rq['text'])<=50 and sum(map(len,rq['text']))<5000
 assert rq.get('context') and any(rq['context'] in t for entry in en.values() for t in entry['english'].values() if t is not None)
 assert not rr.get('isError') and len(out['translations'][0]['translations'])==len(rq['text'])==len(ix)
 batches.append({'prefix':prefix,'texts':len(ix),'characters':sum(map(len,rq['text'])),'requestSHA256':sha(P/(prefix+'-request.json')),'responseSHA256':sha(P/(prefix+'-response.json')),'indexSHA256':sha(P/(prefix+'-index.json'))})
 for i,ident in enumerate(ix):
  q=str(ident.get('id',ident.get('questID')));f=ident['field'];e=en[q]['english'][f];m=my[q][f];pr=prov['fields'][q][f]
  assert rq['text'][i]==e and ident.get('englishSHA256',tsha(e))==tsha(e)
  assert pr['rawDeepLRequestFile']==prefix+'-request.json' and pr['rawDeepLResponseFile']==prefix+'-response.json' and pr['rawDeepLIndexFile']==prefix+'-index.json'
  assert pr['requestIndex']==pr['responseIndex']==i and pr['responseTargetIndex']==0
  assert pr['rawDeepLSHA256']==tsha(out['translations'][0]['translations'][i]['text'])
  assert (q,f) not in seen;seen.add((q,f))
for q in my:
 for f in FIELDS:
  e=en[q]['english'][f];m=my[q][f];a=audit[q]['fields'][f];pr=prov['fields'][q][f]
  assert a['englishSHA256']==pr['englishSHA256']==tsha(e)
  assert all(a[k]==tsha(m) for k in ['myanmarSHA256','editedSHA256','finalEditedSHA256']) and pr['editedSHA256']==tsha(m)
  assert screen[q][f]['englishSHA256']==tsha(e) and screen[q][f]['editedSHA256']==tsha(m)
  assert ((q,f) in seen)==(e is not None)
base=load(W/'maintained-pronunciations.json');pron=load(P/'pronunciations.json');assert all(pron[k]==v for k,v in base.items())
assert len(seen)==55
assert load(P/'held-fields.json')==[]
post=freeze()
receipt={'result':'PASS','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'partition':'dalaran_routes','questIDs':12,'fieldSlots':60,'sourcedFields':55,'enabledFields':55,'unavailableSlots':5,'formalHolds':0,'freezeBefore':before,'freezeAfter':post,'sourceReparseAndOwnID':source,'secondaryDifferences':secondary_differences,'fieldHashes':slot_checks,'DeepLChain':{'fields':len(seen),'batches':batches,'allActualInputsMappedOnce':True,'sourceAutoDetected':True,'contextLiteral':True},'canonicalReviewHashAliases':'PASS','maintainedPronunciationCoresPreserved':len(base),'scopedVerifierScriptSHA256':sha(vp),'semanticScriptSHA256':sha(sp),'scopedVerifierReceiptSHA256':sha(OUT/'dalaran_routes-review-raw.json'),'semanticReceiptSHA256':sha(OUT/'dalaran_routes-review-semantic.json'),'nativeMyanmarProofreading':'pending','currentLiveVerification':'not tested','controllerVerification':'not tested'}
write(OUT/'dalaran_routes-review-checks.json',receipt)
print(json.dumps({'result':'PASS','quests':12,'slots':60,'sourced':55,'enabled':55,'frozenFiles':len(manifest['sha256']),'secondaryDifferences':[(x['id'],x['field']) for x in secondary_differences],'receiptSHA256':sha(OUT/'dalaran_routes-review-checks.json')},ensure_ascii=False))
