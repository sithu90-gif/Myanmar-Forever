from pathlib import Path
import json,hashlib,sys,runpy,re,copy,datetime,html
W=Path(__file__).resolve().parents[1];P=W/'desolace_routes';D=W/'independent-review';R=W.parent/'Myanmar-Forever-v1.2.31'
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ts=lambda t:hashlib.sha256(t.encode('utf8')).hexdigest() if t is not None else None
write=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
manifest=P/'frozen-artifact-hashes.json';pin='b40bbf3f622c5727a452cf38a6d5dee7a01d5ea6da7f50c1d5ca0998d4d29ef9';assert sha(manifest)==pin
frozen=read(manifest)['sha256'];before={n:sha(P/n) for n in frozen};assert before==frozen
original=Path.write_text
v=W/'verify_workers.py';target=P/'raw-source-proof-audit-desolace_routes.json';raw=D/'desolace_routes-review-raw.json'
def redirect_raw(path,*args,**kwargs):
 assert path.resolve()==target.resolve(),('unexpected write',path)
 return original(raw,*args,**kwargs)
prior=sys.argv[:]
try:
 Path.write_text=redirect_raw;sys.argv=[str(v),'desolace_routes'];runpy.run_path(str(v),run_name='__main__')
finally:Path.write_text=original;sys.argv=prior
# Execute actual shared semantic validation with owned input scope; all check predicates and original negatives unchanged.
src=W/'check_semantics.py';code=src.read_text(encoding='utf8');a=code.index('s=read(');z=code.index("for k,h in s[")
code=code[:a]+"s=read(P/'semantic-contracts.json');identity=read(P/'identity-contracts.json');primaryIds=identity['contracts'];extraIds=[];ids=primaryIds;d=read(P/'edited.json');src=read(P/'english-sources.json')\n"+code[z:]
semantic=D/'desolace_routes-review-semantic-raw.json'
def redirect_semantic(path,*args,**kwargs):
 assert path.resolve()==(W/'contract-negative-cases.json').resolve(),('unexpected write',path)
 return original(semantic,*args,**kwargs)
ns={'__file__':str(src),'__name__':'__main__','P':P}
try:Path.write_text=redirect_semantic;exec(compile(code,str(src),'exec'),ns)
finally:Path.write_text=original
negative=ns['negative'];cases=ns['cases']
negative('Independent swap unequal Myrmidon/Sorceresses counts preserving 7/7/5 multiset','6143','objective',lambda t:t.replace(' 7 ကောင်',' SWAP ကောင်',1).replace(' 5 ကောင်',' 7 ကောင်',1).replace(' SWAP ကောင်',' 5 ကောင်',1))
negative('Independent invert only-survivor clause','6143','detail',lambda t:t.replace('ငါကလွဲလို့ အားလုံးကို သတ်သွားကြတယ်','ငါ့ကိုပါ အားလုံးကို သတ်သွားကြတယ်'))
negative('Independent invert truth condition','93128','complete',lambda t:t.replace('မင်း ပြောတာ မှန်တယ်ဆိုရင်','မင်း ပြောတာ မမှန်ဘူးဆိုရင်'))
negative('Independent remove no-authority negation','93128','complete',lambda t:t.replace('မရှိဘူး','ရှိတယ်'))
negative('Independent reverse northwest of speaker','6027','detail',lambda t:t.replace('အနောက်မြောက်ဘက်','အရှေ့မြောက်ဘက်'))
negative('Independent reverse both north relations','6143','detail',lambda t:t.replace('မြောက်ဘက်','တောင်ဘက်'))
negative('Independent reverse mouthpiece and horn stages','1381','detail',lambda t:t.replace('ပါးစပ်ခံ ရတဲ့အထိ ဆက်သတ်ပါ','STAGE_TMP').replace('ပြီးမှ ဦးချိုမှုတ်တံကို မှုတ်ပါ','ပါးစပ်ခံ ရတဲ့အထိ ဆက်သတ်ပါ').replace('STAGE_TMP','ပြီးမှ ဦးချိုမှုတ်တံကို မှုတ်ပါ'))
negative('Independent replace statue hand placement with foot','6027','detail',lambda t:t.replace('ရဲ့ လက်ပေါ်မှာ ဒီကျောက်မျက်ကို တင်လိုက်ပါ','ရဲ့ ခြေထောက်ပေါ်မှာ ဒီကျောက်မျက်ကို တင်လိုက်ပါ'))
negative('Independent fabricate absent Progress','6143','progress',lambda t:'Invented current Progress')
sem=read(semantic);sem['negativeCases']=cases;sem['actualSharedValidatorSHA256']=sha(src);sem['independentExtraNegatives']=9;write(semantic,sem)
# Recheck each canonical hash alias and each paragraph/marker/digit boundary independently.
english=read(P/'english-sources.json');edited=read(P/'edited.json');audits={str(x['id']):x for x in read(P/'review-audit.json')};boundary=read(P/'source-boundaries.json');sanity=read(P/'source-sanity.json');sel=read(W/'selection.json');metadata=read(W/'metadata.json');rootown=read(W/'current-primary-own-id-metadata.json')['records'];pns=read(P/'pronunciations.json');maintained=read(W/'maintained-pronunciations.json');exceptions=read(P/'annotation-exceptions.json');decoder=json.JSONDecoder();fieldrows=[];ownrows=[]
sys.path.insert(0,str(R/'tools'));from fetch_quest_sources import parse_wowhead
for row in sel['groups']['desolace_routes']:
 q=str(row['id']);rawhtml=(P/(q+'-wowhead.html')).read_text(encoding='utf8');assert parse_wowhead(rawhtml)==english[q]['english']
 own=[decoder.raw_decode(rawhtml[m.end():])[0] for m in re.finditer(r'\$\.extend\(g_quests\['+q+r'\],\s*',rawhtml)];assert own and all(x==own[0] for x in own)
 gathers=[]
 for m in re.finditer(r'WH\.Gatherer\.addData\(\s*5\s*,\s*\d+\s*,\s*',rawhtml):
  table=decoder.raw_decode(rawhtml[m.end():])[0]
  if q in table:gathers.append(table[q])
 assert gathers and all(x==gathers[0] for x in gathers)
 assert own[0]==sanity[q]['ownQuestObject']==rootown[q]['ownQuest'];assert gathers==sanity[q]['ownGathererRecordsAcrossAllCalls'];assert gathers[0]==rootown[q]['ownGatherer']
 assert row['installedRecord']==metadata[q]==sanity[q]['installedRecord'];assert row['metadata']==sanity[q]['installedSummary'];assert row['uaVariants']==boundary[q]['allUAvariants'];assert len(row['uaVariants'])==sanity[q]['UAvariantsReviewed']
 assert own[0]['id']==int(q) and own[0]['name']==english[q]['english']['title'];assert gathers[0]['reqclass']==0 and gathers[0]['reqrace']==0
 assert own[0]['level']==row['metadata']['5'] and own[0]['reqlevel']==row['metadata']['4']
 assert 'This quest is no longer available within the game.' not in rawhtml
 ownrows.append({'id':int(q),'ownQuest':own[0],'ownGathererRecords':gathers,'sourceHTMLSHA256':sha(P/(q+'-wowhead.html')),'installedRecordSHA256':ts(json.dumps(metadata[q],sort_keys=True,ensure_ascii=False)),'UAvariants':len(row['uaVariants']),'UAEnglishAliases':[x['en'] for x in row['uaVariants']]})
 for f,en in english[q]['english'].items():
  my=edited[q][f];a=audits[q]['fields'][f];b=boundary[q]['fields'][f]
  assert a['englishSHA256']==b['englishSHA256']==ts(en)
  for k in ['myanmarSHA256','editedSHA256','finalEditedSHA256']:assert a[k]==ts(my),(q,f,k)
  assert b['editedSHA256']==ts(my)
  pars=lambda t:len(t.split('\n\n')) if t is not None else 0
  assert pars(en)==pars(my)==b['paragraphsEnglish']==b['paragraphsMyanmar']
  marks=lambda t:re.findall(r'<[^>]+>',t or '')
  assert marks(en)==marks(my)==b['markersEnglish']==b['markersMyanmar']
  assert re.findall(r'\d+',en or '')==re.findall(r'\d+',my or '')
  fieldrows.append({'id':int(q),'field':f,'englishSHA256':ts(en),'reviewedMyanmarSHA256':ts(my),'paragraphs':pars(en),'markers':marks(en),'state':'available' if en is not None else 'unavailable'})
# Current final group checkpoints and canonical aliases are all current; historical checkpoints are explicitly historical.
for group in read(P/'review-groups.json'):
 for n,h in group['currentFinalReviewedArtifactSHA256'].items():assert sha(P/n)==h,(group['group'],n)
 for q,fs in group['finalReadFields'].items():
  for f,h in fs.items():assert h['englishSHA256']==ts(english[q]['english'][f]) and h['finalEditedSHA256']==ts(edited[q][f])
# Every genuine raw request slot accounted once by actual validator; additionally inspect auto-source/context and actual content payload consistency.
prov=read(P/'comparison-provenance.json');deepl=[]
for batch in prov['batchFiles']:
 req=read(P/batch['requestFile']);resp=read(P/batch['responseFile']);structured=resp['structuredContent'];assert not resp['isError'];assert 'sourceLang' not in req and 'source_lang' not in req and 'customInstructions' not in req
 assert req['targetLangs']==['MY'] and len(req['text'])<=50 and sum(map(len,req['text']))<5000
 assert any(t.startswith(req['context']) or req['context'] in t for t in req['text'])
 payloads=[]
 for x in resp['content']:
  if x['type']=='text':
   try:payloads.append(json.loads(x['text']))
   except json.JSONDecodeError:pass
 assert payloads and any(x.get('translations')==structured['translations'] for x in payloads)
 assert structured.get('ignoredParameters')==['context']
 deepl.append({**batch,'requestLimit':'PASS','sourceAutoDetected':True,'literalSourceContextSubmitted':True,'contextActuallyUsed':False,'responseContentMatchesStructuredTranslations':True})
for term,pron in pns.items():
 if term in maintained:assert maintained[term]==pron,(term,'maintained pronunciation changed')
# Manually selected whole source identities per independently displayed field; common descriptive nouns do not become names.
identity={
'1373':{'title':['Ongeku'],'detail':['Gelkis','Magram','draenethyst','Swamp of Sorrows','lost one Ongeku'],'objective':['Gelkis','Draenethyst Shard','Uthek the Wise','Gelkis Village','Desolace'],'progress':['Gelkis'],'complete':['Gelkis']},
'93128':{'title':['Khan Jehn'],'detail':['Uthek','Khan Shaka','Gelkis Village','Valley of Bones','Magram','Khan Jehn'],'objective':['Gelkis','Khan Jhen','Magram Village','Uthek the Wise','Gelkis Village','Desolace'],'progress':['Valley of Bones'],'complete':['Khan Jehn','Nerlokh']},
'1375':{'title':['Khan Shaka'],'detail':['Magram','Gelkis','Khan','Khan Shaka'],'objective':['Magram','Head of Khan Shaka','Warug','Magram Village','Desolace'],'progress':['Magram'],'complete':['Khan Shaka','Magram']},
'1380':{'title':['Khan Hratha'],'detail':['Magram','Maraudine','Khan Hratha','Maraudine War Horn','Valley of Spears','War Horn Mouthpiece','Maraudine centaur','centaur'],'objective':['Gelkis','Maraudine Key Fragment','Uthek the Wise','Gelkis Village'],'progress':['Khan Hratha'],'complete':['Khan Hratha','Maraudine','Gelkis']},
'1381':{'title':['Khan Hratha'],'detail':['Gelkis','Khan','Maraudine','Khan Hratha','Valley of Spears','War Horn Mouthpiece','Maraudine centaur'],'objective':['Magram','Maraudine Key Fragment','Warug','Magram Village','Desolace'],'progress':['Magram'],'complete':['Khan Hratha','Magram','centaur','Desolace']},
'6142':{'title':[],'detail':['soft-shelled clam meat','Soft-shelled clams'],'objective':['Soft-shelled Clam Meat',"Mai'Lahii",'Shadowprey Village'],'progress':['soft-shelled clam meat'],'complete':['witch doctor',"Mai'Lahii"]},
'6143':{'title':[],'detail':['Ranazjar Isle','naga'],'objective':['Slitherblade Myrmidon','Slitherblade Naga','Slitherblade Sorceresses','Drulzegar','Shadowprey','Desolace'],'progress':[],'complete':['naga']},
'5381':{'title':['Hand of Iruxos'],'detail':['Burning Blade','Demon Box','Hand of Iruxos','Mannoroc Coven','demon pick','Thunder Axe Fortress'],'objective':['Demon Box','Demon Pick','Thunder Axe Fortress','Taiga Wisemane','Shadowprey Village'],'progress':['Demon Box'],'complete':['Demon Box','Hand of Iruxos']},
'5581':{'title':['Legion'],'detail':['Hand of Iruxos','Mannoroc Coven'],'objective':['Mannoroc Coven','Taiga Wisemane','Shadowprey Village'],'progress':['Mannoroc Coven'],'complete':['Azeroth']},
'6027':{'title':['Book of the Ancients'],'detail':['Gem of the Serpent','Serpent Statue','Ranazjar Isle','Book of the Ancients','naga'],'objective':['Book of the Ancients','Azore Aldamort','Ethel Rethor'],'progress':['Book of the Ancients'],'complete':['Book of the Ancients']}}
for q,fs in identity.items():
 for f,terms in fs.items():
  for term in terms:assert term+' ('+pns[term]+')' in edited[q][f],(q,f,term,'whole field annotation')
# Explicit core reconciliation for new compounds and spelling variants.
corechecks={'Khan':'ခါန်','centaur':'ဆန်တော','Demon':'ဒီမွန်','witchdoctor':'ဝစ်ချ်ဒေါက်တာ'}
for term,pron in corechecks.items():assert any(k.casefold()==term.casefold() and v==pron for k,v in maintained.items()),term
for term in ['Khan Jehn','Khan Jhen','Khan Shaka','Khan Hratha','Head of Khan Shaka']:assert 'ခါန်' in pns[term]
for term in ['Demon Box','demon pick','Demon Pick']:assert 'ဒီမွန်' in pns[term]
# Frozen boundary recheck after every actual check.
after={n:sha(P/n) for n in frozen};assert after==before==frozen and sha(manifest)==pin
out={'result':'PASS','partition':'desolace_routes','questIDs':10,'fieldSlots':50,'availableFields':49,'enabledFields':49,'unavailableFields':[{'id':6143,'field':'progress'}],'formalHolds':0,'fieldHashesAndBoundaryChecks':fieldrows,'actualOwnIDMetadataChecks':ownrows,'actualScopedVerifyWorkers':{'validator':str(v),'validatorSHA256':sha(v),'argv':['desolace_routes'],'onlyWriteRedirected':str(raw),'receiptSHA256':sha(raw),'allValidationLogicExecutedUnchanged':True},'actualSharedSemanticChecks':{'validator':str(src),'validatorSHA256':sha(src),'inputScope':'Only owned Desolace English, edited and contracts; all predicates and original negative cases unchanged','receipt':str(semantic),'receiptSHA256':sha(semantic),'rejectedNegativeCases':len(cases)},'genuineDeepL':{'fields':49,'batches':deepl,'allInputsAccountedExactlyOnce':True,'rawResponseNoFabrication':'Actual content and structured tool payloads match; original frozen raw bytes retained'},'wholeIdentityAnnotations':identity,'wholeIdentityAnnotationCount':sum(len(ts) for fs in identity.values() for ts in fs.values()),'maintainedExactTerms':sum(t in maintained for t in pns),'coreReconciliationsChecked':corechecks,'frozenIntegrity':{'manifestSHA256':pin,'fileCount':len(frozen),'before':before,'after':after},'nativeMyanmarProofreading':'pending','newPronunciationApproval':'pending native review','currentLiveVerification':'not tested','controllerHardwareVerification':'not tested'}
write(D/'desolace_routes-review-checks.json',out)
print(json.dumps({'independentChecks':'PASS','fieldSlots':50,'rawFields':49,'negativeControls':len(cases),'wholeAnnotations':out['wholeIdentityAnnotationCount'],'frozenFilesUnchanged':len(frozen)},ensure_ascii=False))
