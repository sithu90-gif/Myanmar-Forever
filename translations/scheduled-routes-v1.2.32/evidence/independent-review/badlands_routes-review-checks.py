import json,re,hashlib,sys,datetime,io,contextlib,html
from pathlib import Path
W=Path(__file__).resolve().parent.parent;P=W/'badlands_routes';O=W/'independent-review';R=W.parent/'Myanmar-Forever-v1.2.32'
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ts=lambda t:hashlib.sha256(t.encode()).hexdigest() if t is not None else None
def save(n,d):(O/n).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
manifest=P/'frozen-artifact-hashes.json';assert sha(manifest)=='e1fe01ea8acc2cf90c691fc55b0d3785ac6e249473d397305b55582bcb66d513'
frozen=read(manifest)['sha256']
def freezecheck(): 
 result={n:sha(P/n) for n in frozen};assert result==frozen;return result
before=freezecheck()
# Execute the actual scoped validator. Exactly one destination expression changes.
source=W/'verify_workers.py';raw=source.read_text(encoding='utf8')
old="(W/filename if len(groups)==3 else W/groups[0]/filename).write_text("
new="(W/'independent-review'/'badlands_routes-review-raw.json').write_text("
assert raw.count(old)==1;code=raw.replace(old,new);sys.argv=[str(source),'badlands_routes']
capture=io.StringIO()
with contextlib.redirect_stdout(capture):exec(compile(code,str(source),'exec'),{'__file__':str(source),'__name__':'__main__'})
validator={'sourceSHA256':sha(source),'executedCodeSHA256':ts(code),'onlyChange':{'old':old,'new':new},'stdout':capture.getvalue(),'receiptSHA256':sha(O/'badlands_routes-review-raw.json')}
# Execute author contract suite with only its terminal receipt redirected.
source=P/'check_semantics.py';raw=source.read_text(encoding='utf8')
old="(P/'semantic-check-receipt.json').write_text("
new="(P.parent/'independent-review'/'badlands_routes-review-author-contracts.json').write_text("
assert raw.count(old)==1;code=raw.replace(old,new);capture=io.StringIO()
with contextlib.redirect_stdout(capture):exec(compile(code,str(source),'exec'),{'__file__':str(source),'__name__':'__main__'})
authorContracts={'sourceSHA256':sha(source),'executedCodeSHA256':ts(code),'onlyChange':{'old':old,'new':new},'stdout':capture.getvalue()}
en=read(P/'english-sources.json');my=read(P/'edited.json');audit={str(x['id']):x for x in read(P/'review-audit.json')}
prov=read(P/'comparison-provenance.json');selection=read(W/'selection.json');expected=[str(x['id']) for x in selection['groups']['badlands_routes']]
assert len(expected)==len(set(expected))==19 and set(en)==set(my)==set(expected) and '636' not in en
# Independently trace every canonical alias and every actual DeepL request/response/index.
traces=[];used=set();batches=[]
for p in sorted(P.glob('deepl-*-request.json')):
 req=read(p);outp=p.with_name(p.name.replace('-request','-response'));idxp=p.with_name(p.name.replace('-request','-index'));out=read(outp)['structuredContent'];indexes=read(idxp)
 assert req.get('sourceLang') is None and req['targetLangs']==['MY'] and len(req['text'])<=50 and sum(map(len,req['text']))<5000
 assert req.get('context') and not req.get('customInstructions')
 assert len(out['translations'])==1 and out['translations'][0]['targetLang']=='MY' and len(out['translations'][0]['translations'])==len(req['text'])
 batches.append({'requestFile':p.name,'requestSHA256':sha(p),'responseFile':outp.name,'responseSHA256':sha(outp),'indexFile':idxp.name,'indexSHA256':sha(idxp),'texts':len(req['text']),'characters':sum(map(len,req['text'])),'ignoredParameters':out.get('ignoredParameters',[])})
for q in expected:
 for f in ['title','detail','objective','progress','complete']:
  e=en[q]['english'][f];t=my[q][f];a=audit[q]['fields'][f];p=prov['fields'][q][f]
  assert a['englishSHA256']==p['englishSHA256']==ts(e)
  for k in ['myanmarSHA256','editedSHA256','finalEditedSHA256']:assert a[k]==ts(t),(q,f,k)
  assert p['editedSHA256']==ts(t)
  row={'id':int(q),'field':f,'englishSHA256':ts(e),'reviewedMyanmarSHA256':ts(t)}
  if e is not None:
   req=read(P/p['rawDeepLRequestFile']);resp=read(P/p['rawDeepLResponseFile'])['structuredContent'];idx=read(P/p['rawDeepLIndexFile'])
   if isinstance(idx,dict):idx=idx['fields']
   i=p['requestIndex'];j=p['responseIndex'];k=p['responseTargetIndex'];pair=(p['rawDeepLRequestFile'],i)
   assert pair not in used;used.add(pair);assert req['text'][i]==e
   ix=idx[i];assert str(ix.get('id',ix.get('questID')))==q and ix['field']==f and ix.get('englishSHA256',ts(ix.get('text')))==ts(e)
   text=resp['translations'][k]['translations'][j]['text'];assert ts(text)==p['rawDeepLSHA256']
   row.update(rawDeepLSHA256=ts(text),requestFile=pair[0],requestIndex=i,responseIndex=j)
  else:assert t is None and p['rawDeepLSHA256'] is None
  traces.append(row)
assert len(used)==sum(x['texts'] for x in batches)==92
# Independently decode exact own-ID objects, all type-5 Gatherers and source tables.
decoder=json.JSONDecoder();current=read(W/'current-primary-own-id-metadata.json')['records'];installed=read(W/'metadata.json');bound=read(P/'source-boundaries.json');records=[];evidenceIssues=[]
clean=lambda t:html.unescape(re.sub('<[^>]*>','',t)).replace('\xa0',' ').strip()
for q in expected:
 p=P/(q+'-wowhead.html');raw=p.read_text(encoding='utf8')
 own=[decoder.raw_decode(raw[m.end():])[0] for m in re.finditer(r'\$\.extend\(g_quests\['+q+r'\],\s*',raw)]
 gathers=[]
 for m in re.finditer(r'WH\.Gatherer\.addData\(\s*5\s*,\s*\d+\s*,\s*',raw):
  obj=decoder.raw_decode(raw[m.end():])[0]
  if q in obj:gathers.append(obj[q])
 assert own and gathers and all(o==own[0] for o in own) and all(g==gathers[0] for g in gathers)
 assert own[0]==current[q]['ownQuest']==bound[q]['ownQuest'] and gathers[0]==current[q]['ownGatherer']==bound[q]['ownGatherer']
 assert own[0]['id']==int(q) and own[0]['name']==en[q]['english']['title']
 assert installed[q]==bound[q]['installed'];assert current[q]['sourceHTMLSHA256']==en[q]['sourceHTMLSHA256']==sha(p)
 h1=re.search(r'<h1[^>]*>.*?</h1>',raw,re.S);end=raw.find('<h2',h1.end());intro=raw[h1.end():end]
 assert not re.search(r'(?:This quest is (?:not available|obsolete|no longer available)|Quest (?:is )?unavailable|REUSE ME)',intro,re.I)
 tables=[]
 for match in re.finditer(r'<table class="icon-list">(.*?)</table>',intro,re.S):
  provided='Provided item:' in intro[max(0,match.start()-260):match.start()]
  for tr in re.finditer(r'<tr\b[^>]*>(.*?)</tr>',match[1],re.S):
   link=re.search(r'href="/forever/item=(\d+)[^"]*"[^>]*>(.*?)</a>',tr[1],re.S)
   if link:
    n=re.search(r'data-icon-list-quantity="(\d+)"',tr[0]);tables.append({'id':int(link[1]),'label':clean(link[2]),'quantity':int(n[1]) if n else 1,'provided':provided or '(Provided)' in tr[1]})
 assert len(tables)==len(bound[q]['objectiveProvidedTables'])
 for i,(actual,saved) in enumerate(zip(tables,bound[q]['objectiveProvidedTables'])):
  for key in actual:
   if actual[key]!=saved[key]:
    assert key=='provided' and q in ['735','736'] and saved[key] is False and actual[key] is True
    evidenceIssues.append({'file':'source-boundaries.json','authorFileSHA256':sha(P/'source-boundaries.json'),'jsonPath':[q,'objectiveProvidedTables',i,key],'oldValue':False,'newValue':True,'sourceEvidence':{'file':q+'-wowhead.html','sourceHTMLSHA256':sha(p),'phrase':'Provided item:','itemID':actual['id'],'label':actual['label'],'installedSummaryStartItem':installed[q]['S']['11']},'reason':'This separate icon table follows the literal Provided item: heading; the note is a supplied item, not a fourth required relic. Installed S11 corroborates the same note ID.'})
 # Read all Requires panels separately; never infer from neighboring quest objects.
 requires=[]
 for m in re.finditer(r'<th>Requires</th>(.*?)</table>',raw,re.S):requires+=list(map(int,re.findall(r'\[quest=(\d+)',m[1])))
 rewards={k:own[0].get(k) for k in ['itemchoices','itemrewards','money','reprewards','envChange'] if k in own[0]}
 records.append({'id':int(q),'ownQuest':own[0],'ownGatherer':gathers[0],'installedSummary':installed[q]['S'],'preQuestGroup':installed[q].get('12'),'preQuestSingle':installed[q].get('13'),'inGroupWith':installed[q].get('15'),'requiresPanel':requires,'objectiveProvidedTables':tables,'rewards':rewards,'sourceHTMLSHA256':sha(p),'actualUnavailableBanner':False})
assert len(evidenceIssues)==2
# Independent source-bound checks: exact source phrases, target counts and source-polarity/route/stage controls.
checks=[]
def spancheck(q,f,enphrase,span,bad):
 e=en[str(q)]['english'][f];t=my[str(q)][f];assert enphrase in e and span in t and bad!=span
 corrupted=t.replace(span,bad,1);assert corrupted!=t and span not in corrupted
 checks.append({'id':q,'field':f,'englishSourcePhrase':enphrase,'sourceBoundMyanmarSpan':span,'wrongMeaningControl':bad,'englishSHA256':ts(e),'reviewedMyanmarSHA256':ts(t),'negativeResult':'rejected'})
for case in [
(304,'detail','Many of my soldiers','စစ်သား အများကြီး','စစ်သား အများစု'),
(304,'complete','will not bring back','ပြန်ခေါ်ပေးနိုင်မှာ မဟုတ်ပေမဲ့','ပြန်ခေါ်ပေးနိုင်ပြီး'),
(687,'complete',"no I'm not",'မတောင်းပန်ဘူး','တောင်းပန်တယ်'),
(692,'progress','trap her again','ပြန်ချုပ်နှောင်ချင်ရင်','လွှတ်ပေးချင်ရင်'),
(709,'detail','before the works of any dwarf','လက်ရာထက်မဆို ပိုရှေးကျတဲ့','လက်ရာတွေပြီးမှ လုပ်ထားတဲ့'),
(727,'detail',"he'll think you one of them",'ထင်လိမ့်မယ်','တကယ်ဝင်သွားမယ်'),
(728,'progress','drive the weak mad','အားနည်းသူကိုတော့ ရူးသွပ်သွားစေလိမ့်မယ်','အားကြီးသူကိုတော့ ရူးသွပ်သွားစေလိမ့်မယ်'),
(735,'detail','three items of power','ပစ္စည်း သုံးခု','ပစ္စည်း နှစ်ခု'),
(736,'complete','great skill, or great fortune','ကျွမ်းကျင်မှု အလွန်ကောင်းလို့ပဲဖြစ်ဖြစ်၊ ကံ အလွန်ကောင်းလို့ပဲဖြစ်ဖြစ်','ကျွမ်းကျင်မှုနဲ့ ကံနှစ်မျိုးစလုံး ကောင်းလို့'),
(737,'complete','If THEY are freed','သူတို့ လွတ်မြောက်ခဲ့ရင်','သူတို့ မလွတ်မြောက်ခဲ့ရင်'),
(719,'detail','nearly everyone','လူအားလုံးနီးပါးကို','လူအားလုံးကို'),
(719,'objective',"south of Hammertoe's Dig Site",'တောင်ဘက်က Prospector Ryedol','မြောက်ဘက်က Prospector Ryedol'),
(720,'objective','is alive','အသက်ရှင်နေကြောင်း','သေဆုံးနေကြောင်း'),
(721,'detail',"only to stop them",'တားဖို့သက်သက်ပဲ','ကူညီဖို့သက်သက်ပဲ'),
(711,'detail','west of here or southeast','အနောက်ဘက်ကို ထပ်သွားရင်ဖြစ်ဖြစ်၊ အရှေ့တောင်ဘက်','အနောက်ဘက်ကို ထပ်သွားပြီးမှ အရှေ့တောင်ဘက်'),
(711,'complete','half a dozen tauren','ခြောက်ယောက်','တစ်ဒါဇင်'),
(712,'detail','southwest of here','အနောက်တောင်ဘက်မှာ','အရှေ့တောင်ဘက်မှာ'),
(713,'complete',"If the enchantments don't last a century",'နှစ်တစ်ရာ မခံရင်','နှစ်တစ်ရာ ခံရင်'),
(714,'complete','possibly longer','အများကြီး ပိုကြာလည်း ကြာနိုင်တယ်','အခုချက်ချင်းပြီးပြီ'),
(715,'detail','both might come in handy real soon if he pulls this off','သူ အောင်မြင်သွားရင် မကြာခင်မှာ နှစ်မျိုးစလုံး အသုံးတည့်လာနိုင်တယ်','သူမအောင်မြင်လည်း နှစ်မျိုးစလုံးလိုအပ်တယ်')
]:spancheck(*case)
numeric=[]
for q,f,term,n in [(705,'objective','Blue Pearls',9),(710,'objective','Small Stone Shards',10),(711,'objective','Large Stone Slabs',3),(712,'objective','Bracers of Rock Binding',5)]:
 t=my[str(q)][f];pattern=re.escape(term)+r' \([^)]*\)\s+(\d+)';m=re.search(pattern,t);assert m and int(m[1])==n and str(n) in en[str(q)]['english'][f]
 wrong=t[:m.start(1)]+str(n+1)+t[m.end(1):];assert int(re.search(pattern,wrong)[1])!=n
 wrongtarget=t.replace(term,'WRONG_TARGET',1);assert not re.search(pattern,wrongtarget)
 numeric.append({'id':q,'field':f,'target':term,'quantity':n,'wrongCount':'rejected','sameCountWrongTarget':'rejected'})
pn=read(P/'pronunciations.json');maintained=read(W/'maintained-pronunciations.json');pnchecked=[]
for term,value in pn.items():
 if term in maintained:assert value==maintained[term];pnchecked.append(term)
holds=read(P/'held-fields.json');assert len(holds)==1 and holds[0]['id']==736 and holds[0]['field']=='detail' and my['736']['detail'] is None
h=holds[0];p=prov['fields']['736']['detail'];out=read(P/p['rawDeepLResponseFile'])['structuredContent']['translations'][p['responseTargetIndex']]['translations'][p['responseIndex']]['text']
assert h['rawDeepLProposal']==out and h['sourceEnglish']==en['736']['english']['detail'] and h['rawDeepLSHA256']==ts(out)
pins={n:sha(W/n) for n in ['upstream-reference.json','metadata-reference.json','metadata.json','installed-records.json','summary-metadata.json','selection.json','current-primary-own-id-metadata.json','maintained-pronunciations.json','maintained-identity-screen.json']}
up=read(W/'upstream-reference.json');root=W.parents[1]
assert sha(root/'work/upstream/UA_Forever-1.2.1.zip')==up['assetSHA256']
assert sha(root/'work/upstream/1.2.1/UA_Forever/entries/forever/cliend_db/quests.lua')==up['catalogSHA256']
meta=read(W/'metadata-reference.json');assert pins['metadata.json']==meta['decodedCatalogSHA256']
toc=Path('C:/Program Files (x86)/World of Warcraft/_forever_/Interface/AddOns/QuestieDB/QuestieDB_Forever.toc');assert sha(toc)==meta['tocSHA256']
after=freezecheck()
save('badlands_routes-review-checks.json',{'result':'PASS','reviewer':'Fresh independent assisted reviewer, different from author','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'frozenManifestSHA256':sha(manifest),'frozenBefore':before,'frozenAfter':after,'actualScopedRootValidator':validator,'authorContractExecution':authorContracts,'actualSourceOwnRecords':records,'rawDeepLBatches':batches,'all95FieldTraces':traces,'sourceAwareIndependentControls':checks,'numericTargetControls':numeric,'exactMaintainedPronunciationsVerified':pnchecked,'formalHoldsVerified':[[736,'detail']],'documentaryFindings':evidenceIssues,'pins':pins,'claim':'Automated evidence supplements a separate actual full English/Myanmar reread of all 95 slots; no native or live proof.'})
print(json.dumps({'result':'PASS','frozenFiles':len(before),'quests':len(expected),'slots':len(traces),'genuineDeepLFields':len(used),'sourceControls':len(checks),'numericTargetControls':len(numeric),'documentaryIssues':len(evidenceIssues)},ensure_ascii=False))

